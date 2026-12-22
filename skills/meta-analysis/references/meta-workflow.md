# Systematic Review, Multilevel Meta-Analysis & Journal Submission Workflow (8 Stages)

Detailed checklists, CLI commands, and prompt templates for PRISMA 2020-compliant Systematic Reviews, Multilevel Meta-Analyses, and Native EndNote 21 Manuscript Compilation.

---

## Stage 1: PICOS Framework, Multi-Database Boolean Search & Registry/Citation Audit
- **Recommended Tier**: Tier 1 (Deep Reasoning — e.g., Gemini 4 Carbon)
- **Checklist**:
  - [ ] PICOS strictly defined (Population, Intervention, Comparator, Outcome hierarchy, Study design)
  - [ ] MeSH / controlled vocabulary paired with free-text `[tiab]` / `TS=` / `TITLE-ABS-KEY` blocks across $\ge 5$ databases
  - [ ] Unsearched subscription databases (e.g., Embase / CINAHL) explicitly documented as a search limitation
  - [ ] Standalone trial registries (`ClinicalTrials.gov` API v2, `OSF Registries`, regional WHO ICTRP registries) and backward/forward `CrossRef` citation networks audited with exact counts
  - [ ] Any post-registration refinements transparently documented per **PRISMA 2020 Item 24c**

---

## Stage 2: PRISMA 2020 Deduplication, Screening & Cohort Consolidation
- **Recommended Tier**: Tier 3 (High-Throughput) + `scripts/prisma_screen_helper.py`
- **Checklist**:
  - [ ] Raw bibliography exports deduplicated by DOI and normalized title (`prisma_screen_helper.py deduplicate`)
  - [ ] Dual-criteria screening decisions logged (`Include` / `Exclude` / `Unclear` + exact full-text exclusion reasons)
  - [ ] **Cohort Overlap Audit**: Baseline anthropometrics (age, mass, $\text{VO}_{2\text{peak}}$), trial registry IDs, and control-arm outcomes cross-checked across companion articles from the same laboratory; overlapping reports consolidated into a single trial cluster ($k$)

---

## Stage 3: Primary-Source Verification & Sub-Pixel Graphical Calibration
- **Recommended Tier**: Tier 2 (Code) + `scripts/figure_digitizer_calibrator.py`
- **Checklist**:
  - [ ] Enrolled $N$ vs. outcome-analyzed $n$ verified directly against full-text tables and attrition notes
  - [ ] Within-epoch primary outcome hierarchy enforced (e.g., `lnRMSSD > RMSSD > SD1`) to prevent double-counting
  - [ ] **SD vs. SEM Audit**: Every dispersion value checked against `SD = SEM × √n`
  - [ ] **Sub-Pixel Figure Digitization**: Published vector/raster plots calibrated against axis ticks (`max_tick_residual < 0.01`) and cross-validated against at least one exact numerical statistic reported in the same paper; explicitly disclose whether corresponding authors were contacted for raw data
  - [ ] Stratified subgroups (e.g., male/female) combined using exact finite-sample variance pooling (`figure_digitizer_calibrator.py pool-groups`)

---

## Stage 4: Domain-Level RoB 2, Regime-Weight Partitioning & GRADE
- **Recommended Tier**: Tier 1 + Tier 2
- **Checklist**:
  - [ ] Parallel RCTs evaluated with Cochrane RoB 2 (D1–D5) and crossover trials with the RoB 2 crossover extension (including **Domain S** period/carryover and fixed-order calibration bias)
  - [ ] Pooled statistical weights partitioned across experimental regimes (e.g., per-exercise maintenance vs. true post-exercise intervention; High-RoB vs. randomized strata)
  - [ ] GRADE certainty rated across risk of bias, inconsistency, indirectness, imprecision (vs. Optimal Information Size), and publication bias ($k \ge 10$ required for funnel/Egger tests)

---

## Stage 5: Three-Level REML + CR2 Satterthwaite Statistical Synthesis
- **Recommended Tier**: Tier 2 + `scripts/multilevel_reml_cr2.R` (or `scripts/meta_analysis_template.R` when $m = k$)
- **Checklist**:
  - [ ] Small-sample Hedges' $g$ computed using appropriate parallel vs. paired crossover ($r_{\text{xo}} = 0.60$, sensitivity $0.40\text{–}0.80$) variances
  - [ ] Three-level REML (`metafor::rma.mv`, `test = "t"`, `dfs = "contain"`) fitted with block-diagonal imputed covariance matrix ($\rho = 0.60$)
  - [ ] Cheung (2014) Level-2/Level-3 $I^2$ and 95% prediction intervals ($k \ge 3$) exported to JSON
  - [ ] `clubSandwich` CR2 Satterthwaite degrees of freedom ($df_{\text{Satt}}$) reported side-by-side with model $df$; **wider CI prioritized whenever $df_{\text{Satt}} < 4$**
  - [ ] Small-$k$ meta-regressions audited for REML zero-boundary variance truncation ($\hat{\sigma}^2_1 \to 0$), avoiding overfitted `pseudo-R² = 100%` claims
  - [ ] Baseline-imbalanced parallel RCTs audited with final-value, change-score, and $\text{SD}_{\text{post}}$-standardized sensitivity models

---

## Stage 6: Publication Artwork (300-DPI PNG & 600-DPI LZW TIFF)
- **Recommended Tier**: Tier 2
- **Checklist**:
  - [ ] Figures generated programmatically from the R JSON summary (never hand-typed coordinates)
  - [ ] Zero internal title banners inside illustrations; sans-serif Arial/Helvetica labels; lowercase bold **`a`**, **`b`** subpanels for Springer journals
  - [ ] Exported as both 300-DPI `.png` (for `.docx` embedding) and 600-DPI LZW `.tiff` (`Fig1.tiff`, `Fig2.tiff`, ...)

---

## Stage 7: Native EndNote 21 `.docx` & Journal Template Compilation
- **Recommended Tier**: Tier 2 + `scripts/endnote21_docx_engine.py`
- **Checklist**:
  - [ ] Target journal house template verified (e.g., `Springer Basic (author-date)` with 150–250 word structured `Purpose/Methods/Results/Conclusion` abstract, 4–6 keywords, alphabetical `Abbreviations` list, 10-pt Times New Roman, continuous line numbers `<w:lnNumType>`, and PDF `ESM_1.pdf`; or `APA 7th`)
  - [ ] All citations emitted as live EndNote 21 `ADDIN EN.CITE` (and dual base64 `ADDIN EN.CITE.DATA` when XML $\ge 1800$ bytes) + `ADDIN EN.REFLIST` + `settings.xml` `docVars`
  - [ ] Zero bullet characters (`•`), zero `<w:keepNext/>` margin-square tags (`▪`), and zero `\u00a0` non-breaking space marks

---

## Stage 8: Automated 16-Point XML, EndNote & Cross-Artifact Audit
- **Recommended Tier**: Tier 2 + `scripts/audit_manuscript_docx.py`
- **Checklist**:
  - [ ] `audit_manuscript_docx.py` passes all checks (0 headers/shading/pBdr, 0 margin squares/dots, 100% `#000000` text, three-line tables, valid EndNote XML payloads, 0 orphan citations, 0 leaked plain-text citations)
  - [ ] Optional Word COM read-only check verifies total page count, live field count, and zero orphaned headings or blank pages
