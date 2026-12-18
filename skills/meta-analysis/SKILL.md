---
name: meta-analysis
description: End-to-end scientific research workflow skill for Systematic Reviews and Meta-Analyses (PRISMA-compliant). Provides a structured 6-stage SOP, model-tier routing (Gemini-first & model-agnostic), reproducible Python/R scripts, and strict data-integrity guardrails. Use when building PICO/Boolean search strings, deduplicating and screening literature for PRISMA, extracting study data and RoB 2 ratings, running random-effects meta-analyses in R, auditing manuscript-to-data consistency, or synthesizing Discussion mechanisms.
---

# Systematic Review & Meta-Analysis Workflow Skill

This skill orchestrates PRISMA-compliant **Systematic Reviews and Meta-Analyses** across 6 structured stages using a disciplined **model-tier routing strategy** and **reproducible Python/R code templates**.

## Core Operating Guardrails (Non-Negotiable)

1. **Never overwrite raw exports**: Keep raw PubMed/Embase/WoS exports read-only and log every PRISMA count transition.
2. **Never fabricate citations or statistics**: Every reported $k$, $N$, Mean, SD, SMD/MD, $I^2$, and $p$-value must trace directly to a verified source file or R output.
3. **Human-in-the-loop verification**: For all extracted numerical data (Mean, SD, SE, 95% CI, sample size) and RoB 2 / NOS judgments, always flag values for manual verification against the original PDF.
4. **Separate auditing from polishing**: Use conservative, low-hallucination passes for screening, extraction, and number auditing; use expressive passes strictly for academic prose polishing without altering numbers.
5. **Context hygiene**: Start a fresh session/thread when transitioning between major stages, carrying forward only the finalized artifact.

---

## Model-Tier Routing Strategy (Gemini-First & Model-Agnostic)

See `references/model-routing.md` for full details.

| Capability Tier | Recommended Gemini Model | Model-Agnostic Equivalent | Best Used For |
| :--- | :--- | :--- | :--- |
| **Tier 1: Deep Reasoning** | Gemini 4 Carbon | Frontier reasoning model | PICO/Boolean search syntax, PROSPERO design, Discussion mechanisms & limitations |
| **Tier 2: Orchestrator & Code** | Gemini 4 Neon | Balanced flagship / coding agent | End-to-end R statistical synthesis (`meta`/`metafor`), cross-artifact consistency audits, prose polishing |
| **Tier 3: High-Throughput Batch** | Gemini Helium | Fast, low-hallucination worker model | PRISMA title/abstract batch screening, structured data extraction, format cleanup |

---

## 6-Stage Meta-Analysis Workflow

Load `references/meta-workflow.md` for full checklists and copy-ready prompts.

1. **Stage 1 — PICO & Boolean Search Strings** *(Tier 1: Deep Reasoning)*
   - Build database-specific search strings (PubMed MeSH + free text, Embase, Web of Science, Cochrane) and draft PROSPERO registration fields.
2. **Stage 2 — Title/Abstract Screening** *(Tier 3 + `scripts/prisma_screen_helper.py`)*
   - Deduplicate exported records using `scripts/prisma_screen_helper.py`, chunk into JSON batches, and classify (`Include` / `Exclude` / `Unclear` + concise rationale) strictly against inclusion/exclusion criteria.
3. **Stage 3 — Data Extraction & Risk of Bias** *(Tier 3 + Human Verification)*
   - Extract study characteristics, intervention dosages, and outcome metrics into a fixed CSV schema; assist with RoB 2 / NOS judgments while flagging all numerical cells for human double-checking.
4. **Stage 4 — Statistical Synthesis & Sensitivity Analysis** *(Tier 2 + `scripts/meta_analysis_template.R`)*
   - Run random-effects pooling (SMD/MD), heterogeneity ($I^2$, $\tau^2$, $Q$), forest plots, funnel plots, Egger's regression test ($k \ge 10$ guard), subgroup/meta-regression, and leave-one-out sensitivity analyses.
5. **Stage 5 — Cross-Artifact Consistency Audit** *(Tier 2 + Tier 3)*
   - Cross-check PRISMA flow counts, effect direction polarity (intervention vs. control), and every number in the manuscript text against R output tables.
6. **Stage 6 — Discussion & Mechanism Synthesis** *(Tier 1 + Tier 2)*
   - Map biological/physiological mechanisms explaining heterogeneity without over-claiming causality, then polish into concise international journal prose.

---

## Bundled Executable Scripts

- `scripts/prisma_screen_helper.py`: CLI tool for bibliography deduplication (DOI/title), JSON batch preparation for LLM screening, and PRISMA count aggregation.
- `scripts/meta_analysis_template.R`: Reproducible R pipeline for continuous-outcome meta-analyses (`meta`, `metafor`), including forest/funnel plots, Egger's test, and leave-one-out analysis.
