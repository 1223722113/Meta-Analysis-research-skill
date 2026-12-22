---
name: meta-analysis
description: >-
  End-to-end scientific research workflow skill for PRISMA 2020-compliant
  Systematic Reviews, Three-Level REML + CR2 Cluster-Robust Meta-Analyses,
  Methodological Audits, and Native EndNote 21 Journal Submission DOCX
  Compilation (APA 7th & Springer Basic). Use when designing PICOS/Boolean
  searches and registry/citation audits, deduplicating records and overlapping
  participant cohorts, verifying SD vs. SEM or calibrating graphical figures,
  grading RoB 2 and GRADE, running 2-level or 3-level meta-analyses in R with
  small-sample Satterthwaite df_Satt diagnostics, or compiling and auditing
  clean publication-ready Word manuscripts with live EndNote 21 CWYW fields.
---

# Systematic Review, Multilevel Meta-Analysis & Journal Submission Skill

This skill orchestrates publication-grade **Systematic Reviews, Multilevel Meta-Analyses, and Evidentiary Audits** across 8 structured stages using reproducible **Python + R CLI tools**, strict **small-sample statistical guardrails**, and **native OpenXML + EndNote 21 manuscript compilation**.

## Non-Negotiable Scientific & Formatting Guardrails

1. **Zero Fabrication**: Every reported $k$, $m$, $N$, Mean, SD, Hedges' $g$, 95% CI, $df$, $df_{\text{Satt}}$, $I^2$, and $p$-value must trace directly to a verified primary-source table/figure or an executed R/Python output file. Never leave unresolved `[VERIFY]` or `[AUTHOR]` placeholders or internal script paths in final manuscripts.
2. **Cohort-Level Deduplication & Metric Hierarchy**: Consolidate multiple publications reporting the same participant cohort into a single trial cluster ($k$) per Cochrane Handbook unit-of-analysis rules, and enforce a strict prespecified outcome hierarchy (e.g., `lnRMSSD > RMSSD > SD1`) so each arm $\times$ time point contributes at most one primary contrast.
3. **SD vs. SEM & Baseline-Imbalance Auditing**: Cross-check in-text dispersion against figure error bars to prevent treating SEM as SD ($\text{SD} = \text{SEM} \times \sqrt{n}$). Follow Cochrane Handbook §10.5.2 by prioritizing final values over change scores on a uniform $\text{SD}_{\text{post}}$ scale; if severe baseline randomization imbalance forces change-score analysis in a small parallel RCT, run mandatory leave-one-out, raw-final, and $\text{SD}_{\text{post}}$-standardized sensitivity checks.
4. **Small-Sample CR2 & Meta-Regression Restraint**: In three-level REML models (`metafor::rma.mv`) with `clubSandwich` CR2 variance estimation, always report model $df$ and Satterthwaite $df_{\text{Satt}}$ side-by-side. Whenever $df_{\text{Satt}} < 4$, empirical sandwich standard errors can narrow artificially if cluster residuals align (Tipton 2015; Pustejovsky & Tipton 2022)—**anchor primary inference conservatively to the wider CI**. When $k \le 5$, inspect REML variance components ($\hat{\sigma}^2_0 \to \hat{\sigma}^2_1$) for zero-boundary truncation and never claim `pseudo-R² = 100%` as true explained biological heterogeneity.
5. **Transparent Limitations & Neutral Framing**: Explicitly disclose unsearched subscription databases (e.g., Embase/CINAHL) and whether primary authors were contacted for raw data in graphically digitized studies. Maintain an impartial evidence-audit tone without pitching untested compounds ($k = 0$) as future trial advertisements.
6. **Zero-Dot Clean Word OpenXML + Live EndNote 21 Compatibility**: Generated `.docx` files must contain **zero** literal bullet characters (`•`, `▪`, `·`), **zero** `<w:numPr>`, **zero** `<w:keepNext/>` / `<w:keepLines/>` / `<w:pageBreakBefore/>` tags (which render black margin squares `▪` in Word formatting-marks view), and **zero** non-breaking spaces (`\u00a0`), while keeping 100% valid live EndNote 21 `ADDIN EN.CITE` / `ADDIN EN.REFLIST` fields.

---

## Model-Tier Routing Strategy

See `references/model-routing.md` for full quota and context-hygiene rules.

| Capability Tier | Recommended Gemini Model | Model-Agnostic Equivalent | Primary Responsibilities |
| :--- | :--- | :--- | :--- |
| **Tier 1: Deep Reasoning** | Gemini 4 Carbon | Frontier reasoning model | PICOS/PROSPERO design, protocol amendment framing (PRISMA Item 24c), physiological mechanism & peer-review critique defense |
| **Tier 2: Orchestrator & Code** | Gemini 4 Neon | Agentic flagship / coding model | 3-level REML + CR2 R modeling, sub-pixel figure calibration, EndNote 21 OpenXML `.docx` compilation, 16-point XML/prose audit |
| **Tier 3: High-Throughput Batch** | Gemini Helium | Fast, low-hallucination worker | Title/abstract batch screening, structured CSV extraction, citation & registry record logging |

---

## 8-Stage Publication Workflow

Load the corresponding reference file in `references/` before executing complex statistical or manuscript-packaging stages:

1. **Stage 1 — PICOS, Multi-Database Boolean Search & Registry/Citation Audit** *(Tier 1)*
   - Build syntax-verified search strings across bibliographic databases plus standalone trial registries (`ClinicalTrials.gov` API v2, `OSF`, `ReBEC`) and backward/forward `CrossRef` citation tracking. Document any protocol amendments per PRISMA 2020 Item 24c.
2. **Stage 2 — PRISMA 2020 Deduplication, Screening & Cohort Consolidation** *(Tier 3 + `scripts/prisma_screen_helper.py`)*
   - Deduplicate raw exports, screen against PICOS, and audit baseline anthropometrics/trial registrations across included full texts to merge overlapping participant cohorts into unique clusters ($k$).
3. **Stage 3 — Primary-Source Verification & Sub-Pixel Graphical Calibration** *(Tier 2 + `scripts/figure_digitizer_calibrator.py`)*
   - Extract exact arm-level $n$, Mean, and SD. For figure-only outcomes, run linear sub-pixel tick calibration with visual grid overlays and validate against published numerical statistics in the same paper to prove whether error bars depict SD or SEM.
4. **Stage 4 — Domain-Level RoB 2, Regime-Weight Audit & GRADE** *(Tier 1 + Tier 2)*
   - Apply Cochrane RoB 2 (parallel & crossover Domain S) and partition pooled statistical weights by experimental regime (e.g., per-exercise maintenance vs. post-exercise intervention, randomization status) before assigning GRADE certainty.
5. **Stage 5 — Statistical Synthesis: 2-Level or 3-Level REML + CR2 Diagnostics** *(Tier 2 + `scripts/multilevel_reml_cr2.R` / `scripts/meta_analysis_template.R`)*
   - Read `references/multilevel-cr2-statistics.md`. Fit three-level REML models with block-diagonal imputed covariance matrices ($r = \rho = 0.60$, sensitivity $0.40\text{–}0.80$), report exact $df$ and $df_{\text{Satt}}$, enforce the $df_{\text{Satt}} < 4$ conservative CI rule, and audit REML boundary collapse in exploratory meta-regressions.
6. **Stage 6 — Publication Artwork (300-DPI PNG & 600-DPI LZW TIFF)** *(Tier 2)*
   - Render PRISMA 2020 flowcharts, regime-stratified forest plots, and sensitivity robustness plots directly from exported R JSON results (zero internal title banners, lowercase `a`/`b` subpanel labels for Springer journals).
7. **Stage 7 — Native EndNote 21 `.docx` & Journal Template Compilation** *(Tier 2 + `scripts/endnote21_docx_engine.py`)*
   - Read `references/journal-docx-endnote21.md`. Compile pure-black Word `.docx` manuscripts with live EndNote 21 CWYW fields in either **`APA 7th`** or **`Springer Basic (author-date)`** (with ISO 4 journal abbreviations, structured word-limited abstracts, alphabetical `Abbreviations` lists, continuous line numbers, and PDF `ESM_1.pdf` supplements).
8. **Stage 8 — Automated 16-Point XML, EndNote & Cross-Artifact Audit** *(Tier 2 + `scripts/audit_manuscript_docx.py`)*
   - Verify 100% R-JSON-to-manuscript number synchronization, 0 orphan references, 0 plain-text leaked citations, 0 placeholders/internal paths, and 0 bullet dots or `<w:keepNext/>` margin squares.

---

## Bundled Scripts (`skills/meta-analysis/scripts/`)

- `prisma_screen_helper.py`: DOI/title deduplication, JSON batch chunking, and PRISMA count summary.
- `figure_digitizer_calibrator.py`: Sub-pixel axis calibration, verification grid overlay generator, `SEM -> SD` converter, and exact finite-sample group pooling CLI.
- `meta_analysis_template.R`: Classic 2-level random-effects continuous-outcome pipeline (`meta`).
- `multilevel_reml_cr2.R`: Generalized 3-level REML (`metafor::rma.mv`) + `clubSandwich` CR2 Satterthwaite + REML variance-collapse JSON pipeline.
- `endnote21_docx_engine.py`: Reusable OpenXML + live EndNote 21 CWYW (`ADDIN EN.CITE` / `ADDIN EN.REFLIST`) builder for `APA 7th` and `Springer Basic (author-date)`.
- `audit_manuscript_docx.py`: 16-point automated `.docx` XML, EndNote Traveling Library, typography, and zero-dot validator.
