# Native EndNote 21 CWYW Word `.docx` & Journal Template Specification

Technical blueprint for generating submission-ready Microsoft Word (`.docx`) manuscripts directly via Python OpenXML (`xml.etree.ElementTree` + `zipfile`) with **100% live EndNote 21 Cite While You Write (CWYW)** compatibility and **zero Word formatting-mark artifacts**.

---

## 1. Live EndNote 21 CWYW Field Architecture

To ensure Microsoft Word + EndNote 21 recognizes every in-text citation and the bibliography as native, editable dynamic fields (Traveling Library enabled):

1. **Short In-Text Citation Payloads (`len(xml_bytes) < 1800`)**:
   Emit a standard 5-run complex field:
   - `<w:fldChar w:fldCharType="begin"/>`
   - `<w:instrText xml:space="preserve"> ADDIN EN.CITE &lt;EndNote&gt;&lt;Cite...&gt;...&lt;/Cite&gt;&lt;/EndNote&gt; </w:instrText>`
   - `<w:fldChar w:fldCharType="separate"/>`
   - `<w:t xml:space="preserve">(Author 2020)</w:t>` (or narrative `Author (2020)` with `AuthorYear="1"` on `<Cite>`)
   - `<w:fldChar w:fldCharType="end"/>`

2. **Long Multi-Citation Payloads (`len(xml_bytes) >= 1800`)**:
   Word truncates overly long inline `instrText` payloads unless wrapped in EndNote's dual base64 null-terminated `w:fldData` structure:
   - Encode `b64 = base64.b64encode(xml_bytes + b"\x00").decode("ascii")`.
   - Outer `begin` (`<w:fldData>{b64}</w:fldData>`) -> `instrText` `" ADDIN EN.CITE "` -> nested inner complex field (`begin` with identical `<w:fldData>{b64}</w:fldData>` -> `instrText` `" ADDIN EN.CITE.DATA "` -> `end`) -> outer `separate` -> visible `<w:t>` -> outer `end`.

3. **Live Reference List (`ADDIN EN.REFLIST`) & `word/settings.xml` Document Variables**:
   - Wrap the entire alphabetized reference list across paragraphs in a single `ADDIN EN.REFLIST` complex field (`begin` + `instrText` `" ADDIN EN.REFLIST "` + `separate` on the first reference paragraph; `end` at the end of the final reference paragraph).
   - Inject the three required `<w:docVar>` entries in `word/settings.xml`:
     - `EN.InstantFormat`
     - `EN.Layout` (`<Style>APA 7th</Style>` or `<Style>Springer Basic (author-date)</Style>`)
     - `EN.Libraries` (listing all `<record-ids><item>1</item>...</record-ids>`)

---

## 2. Elimination of Word Formatting-Mark Dots (`•`, `▪`, `°`)

When authors open a manuscript in Microsoft Word with **Show/Hide Formatting Marks (`¶`)** enabled, three common OpenXML constructs display distracting dots or black squares:

1. **Literal Bullet Characters & List Numbering**:
   - Never prepend `"• "` (`\u2022`), `"▪"` (`\u25aa`), or `"·"` (`\u00b7`) to numbered items (`1. Population: ...`) or Declaration paragraphs, and omit `<w:numPr>`. Use clean left-aligned or justified body paragraphs.
2. **Left-Margin Black Squares (`▪`)**:
   - Microsoft Word renders a small black square (`▪`) in the left margin next to **every** paragraph carrying `<w:keepNext/>`, `<w:keepLines/>`, `<w:pageBreakBefore/>`, `<w:suppressLineNumbers/>`, or `<w:framePr/>` (in either `word/document.xml` or `word/styles.xml`).
   - **Solution**: Omit all four pagination tags from `document.xml` and `styles.xml`. Prevent orphaned bottom-of-page headings or split figure captions cleanly using explicit `<w:br w:type="page"/>` runs where verified via Word COM PDF export.
3. **Non-Breaking Space Degree Circles (`°`)**:
   - Word displays `\u00a0` (`&nbsp;`) as a small circle (`°`) between words (e.g., `RoB\u00a02`). Always use standard ASCII space `' '` (`\u0020`).

---

## 3. Supported Journal House Templates

### A. `Springer Basic (author-date)` (e.g., *European Journal of Applied Physiology*)
- **Structured Abstract**: Strictly **150–250 words** divided into `Purpose`, `Methods`, `Results`, `Conclusion` (+ prospective registration ID at the end), zero undefined abbreviations, zero citations.
- **Keywords & Abbreviations**: 4–6 semicolon-separated keywords (no `·` middle dots), followed immediately by an alphabetical, tab-stop-aligned (`<w:tab/>`) **`Abbreviations`** list.
- **Body Formatting**: 10-pt Times New Roman, automatic footer page numbers (`PAGE`), automatic continuous line numbering in `<w:sectPr>` (`<w:lnNumType w:countBy="1" w:restart="continuous" w:distance="360"/>`), unnumbered headings (max 3 levels).
- **In-Text Citations**: No comma before year; `and` (not `&`) for two authors — e.g., `(Cheuvront and Kenefick 2014; Sawka et al. 2007)`.
- **Reference List**: `Surname Initials (Year) Article title. ISOJournalAbbr Vol:Pages. https://doi.org/...` (no periods in author initials or journal abbreviations; no `and`/`&` before final author; no issue numbers).
- **Figures, Tables & Supplements**: Bold **`Fig. 1`** (no period after number, no trailing period at end of caption, lowercase bold **`a`**, **`b`** subpanels, no title banners inside artwork; separate 600-DPI LZW `Fig1.tiff` exports); table footnotes denoted by superscript lowercase letters (`a`); supplements cited as **`Online Resource 1`** and exported to PDF as **`ESM_1.pdf`**; declarations grouped under **`Statements and Declarations`**.

### B. `APA 7th`
- **In-Text Citations**: Comma before year; `&` inside parentheses and `and` in narrative prose — e.g., `(Cheuvront & Kenefick, 2014; Sawka et al., 2007)` vs. `Pustejovsky and Tipton (2022)`.
- **Reference List**: `Surname, F. M., & Surname, F. M. (Year). Article title. Full Italicized Journal Title, ItalicVol(Issue), Pages. https://doi.org/...` with 0.5-in (`720` dxa) hanging indent.
