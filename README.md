# Systematic Review & Meta-Analysis Agent Skill

[![Agent Skills Standard](https://img.shields.io/badge/Agent%20Skills-Open%20Standard-2563EB.svg)](https://agentskills.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An open-standard **Agent Skill** + reproducible **Python/R toolkit** for conducting PRISMA-compliant **Systematic Reviews and Meta-Analyses**.

Built with a **Gemini-first yet model-agnostic** routing architecture (Carbon / Neon / Helium), compatible with **Antigravity IDE, Claude Code, Codex, and Gemini CLI**.

> **中文简介**：符合通用 **Agent Skills** 规范的开源 **Meta 分析科研工作流工具**，涵盖从 PICO 布尔检索式、PRISMA 文献去重与批量初筛、数据提取与偏倚评估、R 随机效应合并统计、跨文档一致性核查到 Discussion 撰写的 6 步全流程，内置可直接运行的 Python 去重批处理脚本与 R 统计绘图模板。

---

## Features

- **6-Stage PRISMA SOP**: PICO & Search Strings → Deduplication & Screening → Data Extraction & RoB 2 → Statistical Synthesis (`meta`/`metafor`) → Cross-Artifact Audit → Discussion & Mechanism Synthesis.
- **Model-Tier Routing**:
  - **Tier 1 (Gemini 4 Carbon)**: MeSH/Boolean search syntax, biological mechanisms, limitations.
  - **Tier 2 (Gemini 4 Neon)**: R statistical synthesis, cross-file consistency audits, prose polishing.
  - **Tier 3 (Gemini Helium)**: High-throughput abstract screening, structured data extraction.
- **Executable Scripts**:
  - `prisma_screen_helper.py`: DOI/title bibliography deduplication, JSON batch chunking for LLM screening, and PRISMA count aggregator.
  - `meta_analysis_template.R`: Random-effects Hedges' $g$ synthesis (`meta`), forest/funnel plots, Egger's test ($k \ge 10$ guard), and leave-one-out sensitivity analysis.

---

## Repository Structure

```text
meta-analysis-skill/
├── README.md
├── LICENSE
├── .gitignore
└── skills/
    └── meta-analysis/
        ├── SKILL.md
        ├── references/
        │   ├── meta-workflow.md
        │   └── model-routing.md
        └── scripts/
            ├── prisma_screen_helper.py
            └── meta_analysis_template.R
```

---

## Installation

Copy `skills/meta-analysis/` into your agent's skills directory:

```bash
# Antigravity IDE / Gemini CLI
cp -r skills/meta-analysis ~/.gemini/skills/

# Claude Code
cp -r skills/meta-analysis ~/.claude/skills/

# Project-local (Codex / Generic Agent Skills)
cp -r skills/meta-analysis .agents/skills/
```

---

## Quick Start (Scripts)

### 1. Deduplicate & Batch Literature for PRISMA Screening
```bash
python skills/meta-analysis/scripts/prisma_screen_helper.py deduplicate \
  --input data/raw/pubmed_export.csv \
  --output data/screening/deduped.csv \
  --batch-size 25
```

### 2. Run R Random-Effects Meta-Analysis
```bash
Rscript skills/meta-analysis/scripts/meta_analysis_template.R
```

## License

MIT License.
