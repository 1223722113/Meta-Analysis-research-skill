#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_manuscript_docx.py - Automated OpenXML, EndNote 21 CWYW & Zero-Dot DOCX Auditor.

Verifies:
  1. Zero header parts, zero shading (w:shd), zero paragraph borders (w:pBdr)
  2. Zero keepNext / keepLines / pageBreakBefore / suppressLineNumbers / numPr tags
     (eliminating Microsoft Word left-margin black squares '▪' and auto-bullets)
  3. Zero bullet characters ('•', '▪', '■', '●', '◦', '·') and zero '\u00a0' nbsp marks
  4. 100% pure black (#000000) font colors across document, styles, and footer
  5. Strict minimalist three-line tables (top + bottom + header bottom rule only)
  6. Zero unresolved placeholders ([VERIFY], [UPDATE], [AUTHOR]) or leaked HTML/template tags
  7. 100% valid EndNote 21 Traveling Library XML payloads across all ADDIN EN.CITE
     (and base64 null-terminated ADDIN EN.CITE.DATA) fields + zero orphan references
  8. Live ADDIN EN.REFLIST bibliography wrapper and matching settings.xml EndNote docVars
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOT_CHARS = ["\u2022", "\u25aa", "\u25a0", "\u25cf", "\u25e6", "\u2023", "\u2043", "\u00b7", "\u00a0"]
FORBIDDEN_MARKUP = ["[VERIFY", "[UPDATE", "[AUTHOR", "{{cite:", "{{narr:", "<code>", "</code>", "&amp;"]


def audit_docx(docx_path: Path, expected_style: str | None = None, output_json: Path | None = None) -> dict:
    with zipfile.ZipFile(docx_path, "r") as zf:
        names = zf.namelist()
        droot = ET.fromstring(zf.read("word/document.xml"))
        st_root = ET.fromstring(zf.read("word/styles.xml"))
        sroot = ET.fromstring(zf.read("word/settings.xml")) if "word/settings.xml" in names else None
        froot = ET.fromstring(zf.read("word/footer1.xml")) if "word/footer1.xml" in names else None

    body = droot.find(W + "body")
    checks: dict[str, bool] = {}

    checks["zero_headers"] = all("header" not in n.lower() for n in names)
    checks["zero_shading"] = len(list(droot.iter(W + "shd"))) == 0
    checks["zero_para_borders"] = len(list(droot.iter(W + "pBdr"))) == 0

    margin_square_tags = ("keepNext", "keepLines", "pageBreakBefore", "suppressLineNumbers", "framePr", "numPr")
    checks["zero_margin_square_pagination_tags"] = all(
        len(list(droot.iter(W + t))) == 0 and len(list(st_root.iter(W + t))) == 0
        for t in margin_square_tags
    )

    color_roots = [droot, st_root] + ([froot] if froot is not None else [])
    non_black = [
        el.get(W + "val")
        for rt in color_roots
        for el in rt.iter(W + "color")
        if el.get(W + "val") not in ("000000", "auto", None)
    ]
    checks["pure_black_typography"] = len(non_black) == 0

    all_text = "\n".join("".join(x.text or "" for x in p.iter(W + "t")) for p in body.iter(W + "p"))
    found_dots = [repr(c) for c in DOT_CHARS if c in all_text]
    checks["zero_bullet_dots_and_nbsp"] = len(found_dots) == 0

    found_markup = [tok for tok in FORBIDDEN_MARKUP if tok in all_text]
    checks["zero_placeholders_or_leaked_markup"] = len(found_markup) == 0

    # Three-line tables audit
    tbls = body.findall(W + "tbl")
    tbl_ok = True
    for tbl in tbls:
        tb = tbl.find(f"{W}tblPr/{W}tblBorders")
        if tb is None:
            tbl_ok = False; continue
        bmap = {ch.tag.split("}")[-1]: (ch.get(W + "val"), ch.get(W + "color")) for ch in tb}
        if not (bmap.get("top") == ("single", "000000") and bmap.get("bottom") == ("single", "000000")
                and bmap.get("left", (None,))[0] == "none" and bmap.get("right", (None,))[0] == "none"
                and bmap.get("insideH", (None,))[0] == "none" and bmap.get("insideV", (None,))[0] == "none"):
            tbl_ok = False
    checks["strict_three_line_tables"] = tbl_ok

    # EndNote 21 CWYW fields audit
    cite_fields = 0; valid_xml = 0; cited_recnums: set[int] = set()
    for p in body.iter(W + "p"):
        txt_p = "".join(x.text or "" for x in p.iter(W + "t")).strip()
        if txt_p in ("References", "7. References"):
            break
        depth = 0; pending_xml = None
        for r in p.findall(W + "r"):
            for ch in r:
                tag = ch.tag.split("}")[-1]
                if tag == "fldChar":
                    ft = ch.get(W + "fldCharType")
                    if ft == "begin":
                        depth += 1
                        fd = ch.find(W + "fldData")
                        if fd is not None and fd.text and depth == 1:
                            pending_xml = base64.b64decode(fd.text).rstrip(b"\x00").decode("utf-8")
                    elif ft == "end":
                        depth = max(0, depth - 1)
                elif tag == "instrText":
                    it = ch.text or ""
                    if "ADDIN EN.CITE " in it and "EN.CITE.DATA" not in it:
                        cite_fields += 1
                        xml_str = it[it.index("<EndNote>"):].strip() if "<EndNote>" in it else (pending_xml or "")
                        pending_xml = None
                        try:
                            er = ET.fromstring(xml_str.encode("utf-8"))
                            recs = er.findall("./Cite/record")
                            if recs and all(x.find("rec-number") is not None for x in recs):
                                valid_xml += 1
                            for rn in er.findall("./Cite/RecNum"):
                                cited_recnums.add(int(rn.text))
                        except Exception:
                            pass

    reflist_count = sum(1 for it in droot.iter(W + "instrText") if "ADDIN EN.REFLIST" in (it.text or ""))
    docvars = {dv.get(W + "name"): dv.get(W + "val") or "" for dv in sroot.iter(W + "docVar")} if sroot is not None else {}

    checks["valid_endnote_cite_payloads"] = (cite_fields > 0 and cite_fields == valid_xml)
    checks["single_endnote_reflist_field"] = (reflist_count == 1)
    checks["endnote_settings_docvars_present"] = (
        "EN.InstantFormat" in docvars and "EN.Layout" in docvars and "EN.Libraries" in docvars
    )
    if expected_style:
        checks["expected_endnote_style_match"] = f"<Style>{expected_style}</Style>" in docvars.get("EN.Layout", "")

    lib_xml = docvars.get("EN.Libraries", "")
    lib_ids = {int(x.text) for x in ET.fromstring(lib_xml).findall(".//record-ids/item")} if lib_xml else set()
    checks["zero_orphan_references"] = (len(lib_ids) > 0 and cited_recnums == lib_ids)

    report = {
        "docx": str(docx_path),
        "all_passed": all(checks.values()),
        "cite_field_count": cite_fields,
        "unique_cited_records": len(cited_recnums),
        "checks": checks,
        "found_dots": found_dots,
        "found_markup": found_markup,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit a Word .docx manuscript for OpenXML hygiene and EndNote 21 CWYW validity.")
    parser.add_argument("--docx", required=True, help="Path to target .docx file.")
    parser.add_argument("--style", default=None, help="Optional expected EndNote style name (e.g., 'Springer Basic (author-date)').")
    parser.add_argument("--output", default=None, help="Optional output JSON report path.")
    args = parser.parse_args()

    out_p = Path(args.output) if args.output else None
    rep = audit_docx(Path(args.docx), expected_style=args.style, output_json=out_p)
    for k, ok in rep["checks"].items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    if not rep["all_passed"]:
        sys.exit(1)
    print(f"Success! All {len(rep['checks'])}/{len(rep['checks'])} DOCX & EndNote 21 checks passed ({rep['cite_field_count']} live citations).")


if __name__ == "__main__":
    main()
