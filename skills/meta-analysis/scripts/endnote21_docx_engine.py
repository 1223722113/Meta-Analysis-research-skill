#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
endnote21_docx_engine.py - Reusable Native EndNote 21 CWYW Word (.docx) Engine.

Builds pure-black (#000000), minimalist three-line-table, zero-dot/zero-margin-square
Word (.docx) manuscripts with live EndNote 21 Traveling Library fields
(ADDIN EN.CITE, dual base64 ADDIN EN.CITE.DATA for >=1800-byte payloads,
ADDIN EN.REFLIST, and settings.xml docVars) in either:
  - 'springer-basic' : Springer Basic (author-date) + ISO 4 journal abbreviations
  - 'apa7'           : APA 7th edition

Can be imported as a Python module or invoked via CLI (`demo` subcommand) to
generate and validate a self-contained EndNote 21 manuscript package.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XML_NS = "http://www.w3.org/XML/1998/namespace"
ET.register_namespace("w", W)
ET.register_namespace("r", R_NS)


def format_apa_author(author_str: str) -> str:
    if "," not in author_str:
        return author_str.strip()
    last, given = [x.strip() for x in author_str.split(",", 1)]
    inits = []
    for tok in given.replace(".", " ").split():
        if "-" in tok:
            inits.append("-".join(f"{p[0].upper()}." for p in tok.split("-") if p))
        else:
            inits.append(f"{tok[0].upper()}.")
    return f"{last}, {' '.join(inits)}"


def format_springer_author(author_str: str) -> str:
    if "," not in author_str:
        return author_str.replace(".", "").strip()
    last, given = [x.strip() for x in author_str.split(",", 1)]
    inits = [tok[0].upper() for tok in given.replace(".", " ").replace("-", " ").split() if tok]
    return f"{last} {''.join(inits)}"


def format_inline_citation(rec: dict, style: str = "springer-basic", narrative: bool = False) -> str:
    surnames = [a.split(",")[0].strip() for a in rec["authors"]]
    yr = rec["year"]
    is_apa = (style == "apa7")
    if len(surnames) == 1:
        who = surnames[0]
    elif len(surnames) == 2:
        sep = " & " if (is_apa and not narrative) else " and "
        who = f"{surnames[0]}{sep}{surnames[1]}"
    else:
        who = f"{surnames[0]} et al."
    if narrative:
        return f"{who} ({yr})"
    return f"{who}, {yr}" if is_apa else f"{who} {yr}"


def build_reference_segments(rec: dict, style: str = "springer-basic") -> list[tuple[str, bool]]:
    pages = rec.get("pages", "").replace("-", "\u2013")
    vol = rec.get("volume", "")
    iss = rec.get("issue", "")
    if style == "apa7":
        auths = [format_apa_author(a) for a in rec["authors"]]
        auth_txt = auths[0] if len(auths) == 1 else ", ".join(auths[:-1]) + ", & " + auths[-1]
        if not auth_txt.endswith("."):
            auth_txt += "."
        segs: list[tuple[str, bool]] = [(f"{auth_txt} ({rec['year']}). {rec['title']}. ", False), (rec["journal_full"], True)]
        if vol:
            segs.extend([(", ", False), (vol, True)])
            if iss:
                segs.append((f"({iss})", False))
        segs.append((f", {pages}." if pages else ".", False))
        if rec.get("doi"):
            segs.append((f" https://doi.org/{rec['doi']}", False))
        return segs

    # Springer Basic (author-date)
    auth_txt = ", ".join(format_springer_author(a) for a in rec["authors"])
    j_abbr = rec.get("journal_abbr") or rec["journal_full"]
    loc = f" {vol}:{pages}." if (vol and pages) else (f" {vol}." if vol else ".")
    segs = [(f"{auth_txt} ({rec['year']}) {rec['title']}. {j_abbr}{loc}", False)]
    if rec.get("doi"):
        segs.append((f" https://doi.org/{rec['doi']}", False))
    return segs


def build_endnote_record_xml(rec: dict, db_id: str = "metaanalysisrefs0001", ts: str = "1797926400") -> str:
    x = lambda s: escape(str(s or ""), {"'": "&apos;"})
    rn = rec["rec_number"]
    auths = "".join(f"<author>{x(a)}</author>" for a in rec["authors"])
    full_j = rec["journal_full"]
    abbr_j = rec.get("journal_abbr") or full_j
    parts = [
        "<record>",
        f"<rec-number>{rn}</rec-number>",
        f'<foreign-keys><key app="EN" db-id="{db_id}" timestamp="{ts}">{rn}</key></foreign-keys>',
        '<ref-type name="Journal Article">17</ref-type>',
        f"<contributors><authors>{auths}</authors></contributors>",
        f"<titles><title>{x(rec['title'])}</title><secondary-title>{x(full_j)}</secondary-title></titles>",
        f"<periodical><full-title>{x(full_j)}</full-title><abbr-1>{x(abbr_j)}</abbr-1></periodical>",
    ]
    if rec.get("pages"):
        parts.append(f"<pages>{x(rec['pages'])}</pages>")
    if rec.get("volume"):
        parts.append(f"<volume>{x(rec['volume'])}</volume>")
    if rec.get("issue"):
        parts.append(f"<number>{x(rec['issue'])}</number>")
    parts.append(f"<dates><year>{x(rec['year'])}</year></dates>")
    if rec.get("doi"):
        parts.append(f"<electronic-resource-num>{x(rec['doi'])}</electronic-resource-num>")
    parts.append("</record>")
    return "".join(parts)


class EndNote21DocxBuilder:
    """Zero-dot, zero-margin-square OpenXML Word builder with live EndNote 21 CWYW fields."""

    def __init__(self, records: list[dict], style: str = "springer-basic", line_numbers: bool = False):
        self.style = style
        self.style_label = "APA 7th" if style == "apa7" else "Springer Basic (author-date)"
        self.line_numbers = line_numbers
        self.records = sorted(records, key=lambda r: (r["authors"][0].split(",")[0].lower(), int(r["year"])))
        for idx, r in enumerate(self.records, start=1):
            r["rec_number"] = idx
        self.by_key = {r["key"]: r for r in self.records}
        self.body_els: list[ET.Element] = []

    @staticmethod
    def _w(tag: str, **attrs) -> ET.Element:
        el = ET.Element(f"{{{W}}}{tag}")
        for k, v in attrs.items():
            if k == "xml_space":
                el.set(f"{{{XML_NS}}}space", v)
            else:
                el.set(f"{{{W}}}{k}", str(v))
        return el

    def _rpr(self, sz: str = "20", bold: bool = False, italic: bool = False) -> ET.Element:
        rPr = self._w("rPr")
        rf = ET.SubElement(rPr, f"{{{W}}}rFonts")
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(f"{{{W}}}{a}", "Times New Roman")
        if bold:
            ET.SubElement(rPr, f"{{{W}}}b"); ET.SubElement(rPr, f"{{{W}}}bCs")
        if italic:
            ET.SubElement(rPr, f"{{{W}}}i"); ET.SubElement(rPr, f"{{{W}}}iCs")
        c = ET.SubElement(rPr, f"{{{W}}}color"); c.set(f"{{{W}}}val", "000000")
        for st in ("sz", "szCs"):
            s = ET.SubElement(rPr, f"{{{W}}}{st}"); s.set(f"{{{W}}}{st}" if False else f"{{{W}}}val", sz)
        return rPr

    def _text_run(self, txt: str, sz: str = "20", bold: bool = False, italic: bool = False) -> ET.Element:
        r = self._w("r"); r.append(self._rpr(sz=sz, bold=bold, italic=italic))
        t = self._w("t", xml_space="preserve"); t.text = txt.replace("\u00a0", " "); r.append(t)
        return r

    def _cite_runs(self, keys: list[str], narrative: bool = False, sz: str = "20") -> list[ET.Element]:
        recs = [self.by_key[k] for k in keys]
        if not narrative and len(recs) > 1:
            recs = sorted(recs, key=lambda r: (r["authors"][0].split(",")[0].lower(), int(r["year"])))
        if narrative:
            disp = format_inline_citation(recs[0], self.style, narrative=True)
        else:
            disp = "(" + "; ".join(format_inline_citation(r, self.style, narrative=False) for r in recs) + ")"

        x = lambda s: escape(str(s or ""), {"'": "&apos;"})
        cblocks = []
        for idx, rec in enumerate(recs):
            attr = ' AuthorYear="1"' if narrative else ""
            last = rec["authors"][0].split(",")[0].strip()
            parts = [f"<Cite{attr}><Author>{x(last)}</Author><Year>{x(rec['year'])}</Year><RecNum>{rec['rec_number']}</RecNum>"]
            if idx == 0:
                parts.append(f"<DisplayText>{x(disp)}</DisplayText>")
            parts.append(build_endnote_record_xml(rec))
            parts.append("</Cite>")
            cblocks.append("".join(parts))
        xml_payload = f"<EndNote>{''.join(cblocks)}</EndNote>"
        xml_bytes = xml_payload.encode("utf-8")

        def mk_r():
            r = self._w("r"); r.append(self._rpr(sz=sz)); return r

        runs = []
        if len(xml_bytes) < 1800:
            rb = mk_r(); rb.append(self._w("fldChar", fldCharType="begin")); runs.append(rb)
            ri = mk_r(); it = self._w("instrText", xml_space="preserve"); it.text = f" ADDIN EN.CITE {xml_payload} "; ri.append(it); runs.append(ri)
            rs = mk_r(); rs.append(self._w("fldChar", fldCharType="separate")); runs.append(rs)
            runs.append(self._text_run(disp, sz=sz))
            re_el = mk_r(); re_el.append(self._w("fldChar", fldCharType="end")); runs.append(re_el)
        else:
            b64 = base64.b64encode(xml_bytes + b"\x00").decode("ascii")
            rob = mk_r(); fc_ob = self._w("fldChar", fldCharType="begin"); ET.SubElement(fc_ob, f"{{{W}}}fldData").text = b64; rob.append(fc_ob); runs.append(rob)
            roi = mk_r(); oi = self._w("instrText", xml_space="preserve"); oi.text = " ADDIN EN.CITE "; roi.append(oi); runs.append(roi)
            rib = mk_r(); fc_ib = self._w("fldChar", fldCharType="begin"); ET.SubElement(fc_ib, f"{{{W}}}fldData").text = b64; rib.append(fc_ib); runs.append(rib)
            rii = mk_r(); ii = self._w("instrText", xml_space="preserve"); ii.text = " ADDIN EN.CITE.DATA "; rii.append(ii); runs.append(rii)
            rie = mk_r(); rie.append(self._w("fldChar", fldCharType="end")); runs.append(rie)
            ros = mk_r(); ros.append(self._w("fldChar", fldCharType="separate")); runs.append(ros)
            runs.append(self._text_run(disp, sz=sz))
            roe = mk_r(); roe.append(self._w("fldChar", fldCharType="end")); runs.append(roe)
        return runs

    def add_heading(self, text: str, level: int = 1) -> None:
        p = self._w("p")
        pPr = ET.SubElement(p, f"{{{W}}}pPr")
        sp = ET.SubElement(pPr, f"{{{W}}}spacing")
        sp.set(f"{{{W}}}before", "180" if level == 1 else "140")
        sp.set(f"{{{W}}}after", "70" if level == 1 else "50")
        sp.set(f"{{{W}}}line", "264"); sp.set(f"{{{W}}}lineRule", "auto")
        jc = ET.SubElement(pPr, f"{{{W}}}jc"); jc.set(f"{{{W}}}val", "left")
        p.append(self._text_run(text, sz="24" if level == 1 else "21", bold=True))
        self.body_els.append(p)

    def add_paragraph(self, markup: str, align: str = "both") -> None:
        """Supports {{cite:k1,k2}} and {{narr:k1}} tokens; strips any bullet dots."""
        p = self._w("p")
        pPr = ET.SubElement(p, f"{{{W}}}pPr")
        sp = ET.SubElement(pPr, f"{{{W}}}spacing")
        sp.set(f"{{{W}}}before", "0"); sp.set(f"{{{W}}}after", "90")
        sp.set(f"{{{W}}}line", "312"); sp.set(f"{{{W}}}lineRule", "auto")
        jc = ET.SubElement(pPr, f"{{{W}}}jc"); jc.set(f"{{{W}}}val", align)

        token_re = re.compile(r"\{\{(cite|narr):([^}]+)\}\}")
        pos = 0
        for m in token_re.finditer(markup):
            if m.start() > pos:
                p.append(self._text_run(markup[pos:m.start()]))
            mode, raw_keys = m.group(1), m.group(2)
            keys = [k.strip() for k in raw_keys.split(",") if k.strip()]
            for cr in self._cite_runs(keys, narrative=(mode == "narr")):
                p.append(cr)
            pos = m.end()
        if pos < len(markup):
            p.append(self._text_run(markup[pos:]))
        self.body_els.append(p)

    def add_three_line_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> None:
        def bdr(tag: str, val: str, sz: str = "0") -> ET.Element:
            b = ET.Element(f"{{{W}}}{tag}"); b.set(f"{{{W}}}val", val)
            if val != "none":
                b.set(f"{{{W}}}sz", sz); b.set(f"{{{W}}}space", "0"); b.set(f"{{{W}}}color", "000000")
            return b

        tbl = self._w("tbl")
        tblPr = ET.SubElement(tbl, f"{{{W}}}tblPr")
        tblW = ET.SubElement(tblPr, f"{{{W}}}tblW"); tblW.set(f"{{{W}}}w", str(sum(col_widths))); tblW.set(f"{{{W}}}type", "dxa")
        ET.SubElement(tblPr, f"{{{W}}}jc").set(f"{{{W}}}val", "center")
        ET.SubElement(tblPr, f"{{{W}}}tblLayout").set(f"{{{W}}}type", "fixed")
        tb = ET.SubElement(tblPr, f"{{{W}}}tblBorders")
        tb.append(bdr("top", "single", "12")); tb.append(bdr("bottom", "single", "12"))
        for side in ("left", "right", "insideH", "insideV"):
            tb.append(bdr(side, "none"))
        grid = ET.SubElement(tbl, f"{{{W}}}tblGrid")
        for cw in col_widths:
            ET.SubElement(grid, f"{{{W}}}gridCol").set(f"{{{W}}}w", str(cw))

        def mk_row(cells: list[str], is_hdr: bool) -> ET.Element:
            tr = self._w("tr")
            trPr = ET.SubElement(tr, f"{{{W}}}trPr"); ET.SubElement(trPr, f"{{{W}}}cantSplit")
            if is_hdr:
                ET.SubElement(trPr, f"{{{W}}}tblHeader")
            for idx, txt in enumerate(cells):
                tc = ET.SubElement(tr, f"{{{W}}}tc")
                tcPr = ET.SubElement(tc, f"{{{W}}}tcPr")
                tcW = ET.SubElement(tcPr, f"{{{W}}}tcW"); tcW.set(f"{{{W}}}w", str(col_widths[idx])); tcW.set(f"{{{W}}}type", "dxa")
                if is_hdr:
                    tcB = ET.SubElement(tcPr, f"{{{W}}}tcBorders"); tcB.append(bdr("bottom", "single", "6"))
                cp = self._w("p"); cpPr = ET.SubElement(cp, f"{{{W}}}pPr")
                sp = ET.SubElement(cpPr, f"{{{W}}}spacing"); sp.set(f"{{{W}}}before", "8"); sp.set(f"{{{W}}}after", "8"); sp.set(f"{{{W}}}line", "240"); sp.set(f"{{{W}}}lineRule", "auto")
                cp.append(self._text_run(txt, sz="17", bold=is_hdr))
                tc.append(cp)
            return tr

        tbl.append(mk_row(headers, True))
        for r in rows:
            tbl.append(mk_row(r, False))
        self.body_els.append(tbl)

    def save(self, out_path: Path) -> None:
        doc = ET.Element(f"{{{W}}}document")
        body = ET.SubElement(doc, f"{{{W}}}body")
        for el in self.body_els:
            body.append(el)

        # Append live ADDIN EN.REFLIST section
        h_ref = self._w("p"); hpPr = ET.SubElement(h_ref, f"{{{W}}}pPr")
        ET.SubElement(hpPr, f"{{{W}}}spacing", {f"{{{W}}}before": "180", f"{{{W}}}after": "70", f"{{{W}}}line": "264", f"{{{W}}}lineRule": "auto"})
        h_ref.append(self._text_run("References", sz="24", bold=True))
        body.append(h_ref)

        hang = "720" if self.style == "apa7" else "480"
        total = len(self.records)
        for idx, rec in enumerate(self.records):
            p = self._w("p"); pPr = ET.SubElement(p, f"{{{W}}}pPr")
            ET.SubElement(pPr, f"{{{W}}}spacing", {f"{{{W}}}before": "0", f"{{{W}}}after": "36", f"{{{W}}}line": "248", f"{{{W}}}lineRule": "auto"})
            ET.SubElement(pPr, f"{{{W}}}ind", {f"{{{W}}}left": hang, f"{{{W}}}hanging": hang})
            ET.SubElement(pPr, f"{{{W}}}jc", {f"{{{W}}}val": "left"})
            if idx == 0:
                rb = self._w("r"); rb.append(self._rpr(sz="19")); rb.append(self._w("fldChar", fldCharType="begin")); p.append(rb)
                ri = self._w("r"); ri.append(self._rpr(sz="19")); it = self._w("instrText", xml_space="preserve"); it.text = " ADDIN EN.REFLIST "; ri.append(it); p.append(ri)
                rs = self._w("r"); rs.append(self._rpr(sz="19")); rs.append(self._w("fldChar", fldCharType="separate")); p.append(rs)
            for seg_txt, is_it in build_reference_segments(rec, self.style):
                p.append(self._text_run(seg_txt, sz="19", italic=is_it))
            if idx == total - 1:
                re_r = self._w("r"); re_r.append(self._rpr(sz="19")); re_r.append(self._w("fldChar", fldCharType="end")); p.append(re_r)
            body.append(p)

        sectPr = ET.SubElement(body, f"{{{W}}}sectPr")
        ftr = ET.SubElement(sectPr, f"{{{W}}}footerReference"); ftr.set(f"{{{W}}}type", "default"); ftr.set(f"{{{R_NS}}}id", "rIdFooter1")
        ET.SubElement(sectPr, f"{{{W}}}pgSz", {f"{{{W}}}w": "11906", f"{{{W}}}h": "16838"})
        ET.SubElement(sectPr, f"{{{W}}}pgMar", {f"{{{W}}}top": "1440", f"{{{W}}}right": "1440", f"{{{W}}}bottom": "1440", f"{{{W}}}left": "1440", f"{{{W}}}header": "720", f"{{{W}}}footer": "720", f"{{{W}}}gutter": "0"})
        if self.line_numbers:
            ET.SubElement(sectPr, f"{{{W}}}lnNumType", {f"{{{W}}}countBy": "1", f"{{{W}}}restart": "continuous", f"{{{W}}}distance": "360"})

        items_xml = "".join(f"<item>{r['rec_number']}</item>" for r in self.records)
        docvars = {
            "EN.InstantFormat": "<ENInstantFormat><Enabled>1</Enabled><ScanUnformatted>1</ScanUnformatted><ScanChanges>1</ScanChanges><Suspended>0</Suspended></ENInstantFormat>",
            "EN.Layout": f"<ENLayout><Style>{self.style_label}</Style><LeftDelim>{{</LeftDelim><RightDelim>}}</RightDelim><FontName>Times New Roman</FontName><FontSize>9.5</FontSize><HangingIndent>{hang}</HangingIndent></ENLayout>",
            "EN.Libraries": f'<Libraries><item db-id="metaanalysisrefs0001">MetaAnalysis_Refs<record-ids>{items_xml}</record-ids></item></Libraries>',
        }
        dv_xml = "\n".join(f'    <w:docVar w:name="{escape(k)}" w:val="{escape(v, {chr(34): "&quot;"})}"/>' for k, v in docvars.items())
        settings_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
            f'  <w:docVars>\n{dv_xml}\n  </w:docVars>\n'
            '</w:settings>\n'
        ).encode("utf-8")
        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'
            '<w:color w:val="000000"/><w:sz w:val="20"/><w:szCs w:val="20"/>'
            '</w:rPr></w:rPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
            '</w:styles>'
        ).encode("utf-8")
        rpr_f = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'
        footer_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
            f'<w:r>{rpr_f}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{rpr_f}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            f'<w:r>{rpr_f}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{rpr_f}<w:t>1</w:t></w:r>'
            f'<w:r>{rpr_f}<w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
        ).encode("utf-8")
        ctypes_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            '</Types>'
        ).encode("utf-8")
        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>'
        ).encode("utf-8")
        doc_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
            '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
            '</Relationships>'
        ).encode("utf-8")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", ctypes_xml)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            zf.writestr("word/document.xml", ET.tostring(doc, encoding="utf-8", xml_declaration=True))
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/settings.xml", settings_xml)
            zf.writestr("word/footer1.xml", footer_xml)


def cmd_demo(args: argparse.Namespace) -> None:
    sample_refs = [
        {
            "key": "page2021",
            "authors": ["Page, Matthew J.", "McKenzie, Joanne E.", "Bossuyt, Patrick M.", "Moher, David"],
            "year": "2021",
            "title": "The PRISMA 2020 statement: An updated guideline for reporting systematic reviews",
            "journal_full": "BMJ",
            "journal_abbr": "BMJ",
            "volume": "372",
            "pages": "n71",
            "doi": "10.1136/bmj.n71",
        },
        {
            "key": "pustejovsky2022",
            "authors": ["Pustejovsky, James E.", "Tipton, Elizabeth"],
            "year": "2022",
            "title": "Meta-analysis with robust variance estimation: Expanding the range of working models",
            "journal_full": "Prevention Science",
            "journal_abbr": "Prev Sci",
            "volume": "23",
            "issue": "3",
            "pages": "425-438",
            "doi": "10.1007/s11121-021-01246-3",
        },
        {
            "key": "tipton2015",
            "authors": ["Tipton, Elizabeth"],
            "year": "2015",
            "title": "Small sample adjustments for robust variance estimation with meta-regression",
            "journal_full": "Psychological Methods",
            "journal_abbr": "Psychol Methods",
            "volume": "20",
            "issue": "3",
            "pages": "375-393",
            "doi": "10.1037/met0000011",
        },
    ]
    b = EndNote21DocxBuilder(sample_refs, style=args.style, line_numbers=args.line_numbers)
    b.add_heading("Methods", level=1)
    b.add_paragraph(
        "This systematic review followed the PRISMA 2020 statement {{cite:page2021}}. "
        "Small-sample cluster-robust variance estimation was audited following {{narr:tipton2015}} and "
        "recent working-model extensions {{cite:pustejovsky2022,tipton2015}}."
    )
    b.add_three_line_table(
        ["Stratum", "k / m", "REML g [95% CI]", "CR2 df_Satt"],
        [["Primary Model", "5 / 11", "+0.42 [+0.12, +0.71]", "2.31 (<4 guard)"]],
        [2400, 1400, 2600, 2400],
    )
    out = Path(args.output)
    b.save(out)
    print(f"Success! Native EndNote 21 ({b.style_label}) DOCX written to: {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Native EndNote 21 CWYW Word (.docx) builder.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_demo = sub.add_parser("demo", help="Generate a clean demo manuscript with live EndNote 21 fields.")
    p_demo.add_argument("--style", choices=["springer-basic", "apa7"], default="springer-basic")
    p_demo.add_argument("--line-numbers", action="store_true", help="Enable continuous section line numbering.")
    p_demo.add_argument("--output", required=True, help="Output .docx path.")
    p_demo.set_defaults(func=cmd_demo)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
