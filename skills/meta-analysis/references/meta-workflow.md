# Systematic Review & Meta-Analysis Workflow Reference (6 Stages)

Detailed checklists and copy-pasteable prompt templates for PRISMA-compliant Systematic Reviews and Meta-Analyses.

---

## Stage 1: PICO Framework, Search Strings & PROSPERO
- **Recommended Tier**: Tier 1 (Deep Reasoning — e.g., Gemini 4 Carbon)
- **Checklist**:
  - [ ] PICO/PICOS strictly defined
  - [ ] MeSH / Emtree controlled vocabulary paired with free-text synonyms
  - [ ] Boolean parentheses and field tags (`[tiab]`, `[MeSH]`) verified per database
  - [ ] PROSPERO protocol drafted prior to formal screening

### Prompt Template
```text
Build comprehensive, high-sensitivity Boolean search strings for a systematic review and meta-analysis based on this PICOS:
- Population: [...]
- Intervention/Exposure: [...]
- Comparator: [...]
- Outcomes: [...]
- Study Design: [...]

Output separate, syntax-verified search strategies for:
1. PubMed (combining MeSH terms and [Title/Abstract] free text)
2. Web of Science Core Collection (TS=...)
3. Embase / Cochrane Central
Check all parentheses nesting and flag any overly restrictive terms.
```

---

## Stage 2: Literature Deduplication & Title/Abstract Screening
- **Recommended Tier**: Tier 3 (High-Throughput — e.g., Gemini Helium) + `scripts/prisma_screen_helper.py`
- **Checklist**:
  - [ ] Exported records deduplicated by DOI and normalized title
  - [ ] Inclusion/Exclusion criteria encoded as explicit decision rules
  - [ ] Uncertain records routed to `Unclear` (never silently excluded)
  - [ ] PRISMA flow numbers logged at every step

### Command Example
```bash
python skills/meta-analysis/scripts/prisma_screen_helper.py deduplicate \
  --input data/raw/pubmed_export.csv \
  --output data/screening/deduped.csv \
  --batch-size 25
```

### Prompt Template (Batch Screening)
```text
Screen the following batch of studies strictly against these criteria:
- INCLUDE if: [...]
- EXCLUDE if: [...]

Rules:
- If an abstract lacks enough information to be certain, mark as "Unclear" (err on the side of inclusion for full-text review).
- Output ONLY a valid JSON array with keys: `record_id`, `decision` ("Include" | "Exclude" | "Unclear"), `reason` (max 15 words).
```

---

## Stage 3: Data Extraction & Risk of Bias (RoB 2 / NOS)
- **Recommended Tier**: Tier 3 (High-Throughput) + **Mandatory Human Verification**
- **Checklist**:
  - [ ] Standardized extraction CSV schema locked before extraction
  - [ ] Standard errors (SE), 95% CIs, and medians/IQRs converted with documented formulas
  - [ ] Change-from-baseline vs. post-intervention values distinguished clearly
  - [ ] Every extracted `n`, `Mean`, and `SD` manually verified against the source PDF

### Prompt Template
```text
Extract data from the attached study text into a single CSV row matching these exact columns:
study_id, year, country, design, n_int, n_ctrl, dose, duration_weeks, outcome_name, mean_int, sd_int, mean_ctrl, sd_ctrl, notes

Rules:
- If a value is not reported, write `NA`—NEVER estimate or hallucinate.
- If SE or 95% CI is reported instead of SD, record the raw value in `notes` and mark `sd_int`/`sd_ctrl` as `CONVERT_REQUIRED`.
```

---

## Stage 4: Statistical Synthesis & Sensitivity Analysis
- **Recommended Tier**: Tier 2 (Orchestrator / Code) + `scripts/meta_analysis_template.R`
- **Checklist**:
  - [ ] Random-effects model (REML / DerSimonian-Laird) specified with Hartung-Knapp adjustment if appropriate
  - [ ] Heterogeneity reported ($I^2$, $\tau^2$, Cochran's $Q$, prediction interval)
  - [ ] Forest plot, funnel plot, and Egger's test (when $k \ge 10$) generated
  - [ ] Leave-one-out sensitivity analysis and pre-specified subgroup/meta-regression run

---

## Stage 5: Cross-Artifact Consistency Audit
- **Recommended Tier**: Tier 2 (Orchestrator) + Tier 3 (Worker)
- **Checklist**:
  - [ ] PRISMA diagram arithmetic balances exactly ($N_{identified} - N_{duplicates} = N_{screened}$, etc.)
  - [ ] Effect direction polarity (positive = favors intervention vs. control) is consistent across all studies and plots
  - [ ] Every $k$, total $N$, pooled effect size, 95% CI, $I^2$, and $p$-value in the manuscript matches the R output

### Prompt Template
```text
Audit the attached manuscript text against the R statistical summary output.
List EVERY discrepancy in:
1. Number of included studies (k) and total sample size (N)
2. Pooled effect sizes (SMD/MD) and 95% confidence intervals
3. Heterogeneity metrics (I^2, p-value)
4. Direction of effect interpretation (e.g., whether negative values favor intervention or control)
Output a structured discrepancy table with exact quote, R output value, and required fix.
```

---

## Stage 6: Discussion & Mechanism Synthesis
- **Recommended Tier**: Tier 1 (Mechanism & Limitations) → Tier 2 (Academic Prose Polishing)
- **Checklist**:
  - [ ] Biological/physiological mechanisms linked directly to subgroup/meta-regression findings
  - [ ] Incremental contribution over prior meta-analyses clearly articulated
  - [ ] Certainty of evidence (GRADE) and study limitations discussed candidly
