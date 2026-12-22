# Systematic Review, Multilevel Meta-Analysis & Journal DOCX Agent Skill (`v2.0`)

[![Agent Skills Standard](https://img.shields.io/badge/Agent%20Skills-Open%20Standard-2563EB.svg)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![R metafor + clubSandwich](https://img.shields.io/badge/R-metafor%20%2B%20clubSandwich-1E40AF.svg)](skills/meta-analysis/scripts/multilevel_reml_cr2.R)
[![EndNote 21 Native CWYW](https://img.shields.io/badge/Word%20DOCX-EndNote%2021%20CWYW-059669.svg)](skills/meta-analysis/scripts/endnote21_docx_engine.py)

An open-standard **Agent Skill** and reproducible **Python + R research toolkit** for conducting **PRISMA 2020-compliant Systematic Reviews, Three-Level REML + CR2 Cluster-Robust Meta-Analyses, Methodological Audits, and Native EndNote 21 Journal Submission `.docx` Compilation** (`APA 7th` & `Springer Basic`).

Built with a **Gemini-first yet model-agnostic** routing architecture (Carbon / Neon / Helium), compatible with **Antigravity IDE, Claude Code, Codex, and Gemini CLI**.

> **中文简介**：符合通用 **Agent Skills** 规范的出版级 **系统综述与多水平 Meta 分析全流程开源工具包（v2.0）**。涵盖：多库+注册库（ClinicalTrials.gov / OSF / ReBEC）布尔检索与引文追踪、PRISMA 2020 去重与**重叠队列合并防重算**、原始图形**亚像素坐标轴标定与 SD/SEM 交叉校验**、Cochrane RoB 2 / GRADE 证据审计、**R 三水平 REML 随机效应模型 + `clubSandwich` CR2 小样本 Satterthwaite 自由度（$df_{\text{Satt}} < 4$）稳健推断与方差塌陷诊断**，以及**原生 EndNote 21 动态引文域（`ADDIN EN.CITE` / `ADDIN EN.REFLIST`）+ 零黑点纯净期刊模板（APA 7th / Springer Basic）Word 生成与 16 项自动化 XML 质检**。

---

## Key Capabilities in v2.0

1. **8-Stage PRISMA 2020 & Evidentiary Audit SOP**
   - Multi-database Boolean search + standalone trial-registry (`ClinicalTrials.gov` API v2, `OSF`, `ReBEC`) & forward/backward `CrossRef` citation audits.
   - Cohort-level deduplication across companion articles sharing identical participant samples (Cochrane unit-of-analysis compliance) and within-epoch outcome hierarchy enforcement (e.g., `lnRMSSD > RMSSD > SD1`).
2. **Primary-Source Verification & Sub-Pixel Graphical Calibration (`figure_digitizer_calibrator.py`)**
   - Linear sub-pixel tick calibration with visual grid overlay export, mandatory cross-validation against in-text/abstract reference statistics, `SD = SEM × √n` verification, and exact finite-sample variance pooling across subgroups.
3. **Three-Level REML + CR2 Small-Sample Statistical Engine (`multilevel_reml_cr2.R`)**
   - Handles repeated longitudinal time points and shared control arms via block-diagonal imputed sampling covariance matrices (`clubSandwich::impute_covariance_matrix`) and `metafor::rma.mv(..., test = "t", dfs = "contain")`.
   - Computes Cheung (2014) Level-2/Level-3 $I^2$, 95% prediction intervals, and `CR2` Satterthwaite degrees of freedom ($df_{\text{Satt}}$).
   - **Small-Sample Guardrails** (Tipton 2015; Pustejovsky & Tipton 2022): Automatically flags strata with $df_{\text{Satt}} < 4$ where aligned empirical cluster residuals can artificially narrow CR2 sandwich SEs, anchoring primary inference conservatively to the wider model-based $t$-CI, and detects REML zero-boundary variance truncation ($\hat{\sigma}^2_1 \to 0$) in small-$k$ meta-regressions to prevent overfitted pseudo-$R^2$ claims.
4. **Native EndNote 21 CWYW `.docx` Compiler & 16-Point XML Auditor (`endnote21_docx_engine.py`, `audit_manuscript_docx.py`)**
   - Generates pure-black (`#000000`), minimalist three-line-table Word `.docx` manuscripts with live EndNote 21 Traveling Library fields (`ADDIN EN.CITE`, base64 null-terminated `ADDIN EN.CITE.DATA` for payloads $\ge 1800$ bytes, `ADDIN EN.REFLIST`, and `settings.xml` EndNote `docVars`) plus `.xml`, `.enw`, and `.ris` reference exports.
   - Supports **`APA 7th`** and **`Springer Basic (author-date)`** (with ISO 4 / ISSN LTWA journal abbreviations, continuous line numbering `<w:lnNumType>`, structured 150–250 word abstracts, and alphabetical tab-aligned `Abbreviations` lists).
   - Enforces **strict clean-formatting XML**: zero bullet dots (`•`), zero `<w:keepNext/>` / `<w:keepLines/>` / `<w:pageBreakBefore/>` Word margin-square markers (`▪`), and zero non-breaking space circles (`\u00a0`).

---

## Repository Structure

```text
Meta-Analysis-research-skill/
├── README.md
├── LICENSE
├── .gitignore
├── skills/
│   └── meta-analysis/
│       ├── SKILL.md
│       ├── references/
│       │   ├── meta-workflow.md               # 8-stage checklists & prompt templates
│       │   ├── model-routing.md               # Gemini Carbon/Neon/Helium & model-agnostic routing
│       │   ├── multilevel-cr2-statistics.md   # 3-level REML, CR2 df_Satt < 4 & boundary diagnostics
│       │   └── journal-docx-endnote21.md      # Native EndNote 21 CWYW OpenXML & Springer/APA formatting
│       └── scripts/
│           ├── prisma_screen_helper.py        # DOI/title deduplication, JSON batching & PRISMA counts
│           ├── figure_digitizer_calibrator.py # Sub-pixel axis calibration, grid overlay & SD/SEM pooling
│           ├── meta_analysis_template.R       # Standard 2-level random-effects pipeline (meta)
│           ├── multilevel_reml_cr2.R          # Generalized 3-level REML + CR2 Satterthwaite CLI engine
│           ├── endnote21_docx_engine.py       # Live EndNote 21 CWYW + APA7 / Springer Basic DOCX builder
│           └── audit_manuscript_docx.py       # 16-point automated DOCX XML, EndNote & zero-dot auditor
└── examples/
    └── crd420261633890-multilevel-benchmark/  # Reproducible k=8, m=19 multilevel meta-analysis benchmark
        ├── README.md
        ├── protocol/search_strings.md
        ├── data/extracted_vagal_primary.csv
        ├── scripts/run_benchmark_reml.R
        └── outputs/meta_rerun_results.json
```

---

## Installation

Copy `skills/meta-analysis/` into your AI coding agent's skill directory:

```bash
# Antigravity IDE / Gemini CLI
cp -r skills/meta-analysis ~/.gemini/config/skills/

# Claude Code
cp -r skills/meta-analysis ~/.claude/skills/

# Project-local (Codex / Generic Agent Skills)
cp -r skills/meta-analysis .agents/skills/
```

---

## Quick Start

### 1. PRISMA Deduplication & LLM Batch Preparation
```bash
python skills/meta-analysis/scripts/prisma_screen_helper.py deduplicate \
  --input data/raw/database_export.csv \
  --output data/screening/deduped.csv \
  --batch-size 25
```

### 2. Three-Level REML + CR2 Satterthwaite Meta-Analysis
```bash
Rscript skills/meta-analysis/scripts/multilevel_reml_cr2.R \
  --input examples/crd420261633890-multilevel-benchmark/data/extracted_vagal_primary.csv \
  --output outputs/multilevel_summary.json \
  --r-xo 0.60 \
  --rho 0.60 \
  --group-col paradigm
```

### 3. Sub-Pixel Figure Axis Calibration & Finite-Sample Group Pooling
```bash
python skills/meta-analysis/scripts/figure_digitizer_calibrator.py pool-groups \
  --n1 13 --m1 4.60 --sd1 0.55 \
  --n2 13 --m2 4.70 --sd2 0.61 \
  --output outputs/pooled_cohort.json
```

### 4. Build & Audit a Native EndNote 21 `.docx` Manuscript (`Springer Basic` or `APA 7th`)
```bash
python skills/meta-analysis/scripts/endnote21_docx_engine.py demo \
  --style springer-basic \
  --line-numbers \
  --output outputs/demo_springer_endnote21.docx

python skills/meta-analysis/scripts/audit_manuscript_docx.py \
  --docx outputs/demo_springer_endnote21.docx \
  --style "Springer Basic (author-date)"
```

---

## License

Released under the [MIT License](LICENSE).
