#!/usr/bin/env python3
"""
prisma_screen_helper.py - PRISMA Bibliography Deduplication & Batch Screening Helper

Subcommands:
  deduplicate : Deduplicates exported literature CSV by DOI and normalized title,
                writes a clean screening table, and optionally splits into JSON batches
                for high-throughput LLM screening (e.g., Gemini Helium).
  summarize   : Aggregates screening decisions (Include/Exclude/Unclear) into PRISMA counts.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd


def normalize_title(text: object) -> str:
    if pd.isna(text):
        return ""
    cleaned = re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()
    return cleaned


def normalize_doi(text: object) -> str:
    if pd.isna(text):
        return ""
    doi = str(text).strip().lower()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    return doi


def cmd_deduplicate(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input CSV not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)
    total_identified = len(df)

    # Identify title & doi columns case-insensitively
    col_map = {c.lower(): c for c in df.columns}
    title_col = col_map.get(args.title_col.lower())
    doi_col = col_map.get(args.doi_col.lower())
    abstract_col = col_map.get(args.abstract_col.lower())

    if not title_col:
        print(f"[ERROR] Title column '{args.title_col}' not found in {list(df.columns)}", file=sys.stderr)
        sys.exit(1)

    df["_norm_title"] = df[title_col].apply(normalize_title)
    if doi_col:
        df["_norm_doi"] = df[doi_col].apply(normalize_doi)
    else:
        df["_norm_doi"] = ""

    # Deduplicate first by non-empty DOI, then by normalized title
    seen_dois = set()
    seen_titles = set()
    keep_indices = []

    for idx, row in df.iterrows():
        d = row["_norm_doi"]
        t = row["_norm_title"]
        if d and d in seen_dois:
            continue
        if t and t in seen_titles:
            continue
        if d:
            seen_dois.add(d)
        if t:
            seen_titles.add(t)
        keep_indices.append(idx)

    deduped = df.loc[keep_indices].drop(columns=["_norm_title", "_norm_doi"]).reset_index(drop=True)
    deduped.insert(0, "record_id", [f"REC_{i+1:05d}" for i in range(len(deduped))])

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    deduped.to_csv(output_path, index=False)

    removed = total_identified - len(deduped)
    print(f"[PRISMA] Records identified : {total_identified}")
    print(f"[PRISMA] Duplicates removed : {removed}")
    print(f"[PRISMA] Records to screen  : {len(deduped)}")
    print(f"[OK] Deduplicated CSV saved : {output_path}")

    if args.batch_size and args.batch_size > 0:
        batch_dir = output_path.parent / "batches"
        batch_dir.mkdir(parents=True, exist_ok=True)
        for start in range(0, len(deduped), args.batch_size):
            chunk = deduped.iloc[start : start + args.batch_size]
            records = []
            for _, r in chunk.iterrows():
                records.append(
                    {
                        "record_id": r["record_id"],
                        "title": "" if pd.isna(r[title_col]) else str(r[title_col]),
                        "abstract": ""
                        if (not abstract_col or pd.isna(r[abstract_col]))
                        else str(r[abstract_col]),
                    }
                )
            batch_file = batch_dir / f"batch_{(start // args.batch_size) + 1:03d}.json"
            batch_file.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Created JSON screening batches in: {batch_dir}")


def cmd_summarize(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Screened file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    if input_path.suffix.lower() == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        df = pd.DataFrame(data)
    else:
        df = pd.read_csv(input_path)

    if "decision" not in df.columns:
        print("[ERROR] Screened file must contain a 'decision' column.", file=sys.stderr)
        sys.exit(1)

    counts = df["decision"].astype(str).str.strip().str.title().value_counts()
    print("=== PRISMA Title/Abstract Screening Summary ===")
    print(f"Total screened : {len(df)}")
    for k, v in counts.items():
        print(f"  {k:<12}: {v}")


def main() -> None:
    parser = argparse.ArgumentParser(description="PRISMA deduplication and batch screening utility.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_dedup = subparsers.add_parser("deduplicate", help="Deduplicate bibliography CSV and create screening batches.")
    p_dedup.add_argument("--input", required=True, help="Raw bibliography CSV exported from PubMed/Scopus/WoS.")
    p_dedup.add_argument("--output", required=True, help="Output deduplicated CSV.")
    p_dedup.add_argument("--title-col", default="Title", help="Title column name (default: Title).")
    p_dedup.add_argument("--doi-col", default="DOI", help="DOI column name (default: DOI).")
    p_dedup.add_argument("--abstract-col", default="Abstract", help="Abstract column name (default: Abstract).")
    p_dedup.add_argument("--batch-size", type=int, default=25, help="Records per JSON batch (0 to disable).")
    p_dedup.set_defaults(func=cmd_deduplicate)

    p_sum = subparsers.add_parser("summarize", help="Summarize Include/Exclude/Unclear decisions.")
    p_sum.add_argument("--input", required=True, help="Screened CSV or JSON file containing a 'decision' column.")
    p_sum.set_defaults(func=cmd_summarize)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
