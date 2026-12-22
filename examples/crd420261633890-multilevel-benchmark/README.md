# Reproducible Multilevel Meta-Analysis Benchmark (`PROSPERO: CRD420261633890`)

This folder provides a clean, self-contained, open-source statistical benchmark demonstrating the **Three-Level REML + Small-Sample `clubSandwich` CR2 Satterthwaite** workflow on a longitudinal exercise-dehydration and cardiac vagal HRV dataset ($k = 8$ deduplicated trial clusters across 10 publications, $m = 19$ primary contrasts, $N = 127$ participants).

> **Data & Copyright Hygiene**: Only aggregate study-level effect-size statistics (`data/extracted_vagal_primary.csv`), reproducible Boolean search protocols (`protocol/search_strings.md`), and portable R modeling code (`scripts/run_benchmark_reml.R`) are included here under the MIT License (no third-party copyrighted publisher PDFs).

---

## Methodological Highlights Demonstrated

1. **Cohort-Level Consolidation**: Three companion articles sharing an identical $N = 31$ cohort are merged into a single three-arm crossover cluster (`C03`), preventing unit-of-analysis triple-counting.
2. **Outcome Hierarchy Deduplication**: Enforces `lnRMSSD > RMSSD > SD1` so each arm $\times$ recovery time point contributes at most one primary contrast.
3. **Small-Sample CR2 $df_{\text{Satt}} < 4$ Guardrail**: Demonstrates why empirical `CR2` sandwich standard errors can narrow below model-based REML $t$-intervals when $\hat{\sigma}^2_{\text{between}} = 0$ and cluster residuals align (e.g., Thermoneutral $k = 4$: model 95% CI `[+0.10, +0.85]`, $df = 3$ vs. CR2 `[+0.23, +0.72]`, $df_{\text{Satt}} = 1.68 < 4$), anchoring primary inference conservatively to the wider model-based $t$-CI per Tipton (2015) and Pustejovsky & Tipton (2022).
4. **REML Zero-Boundary Variance-Collapse Diagnostics**: Demonstrates small-$k$ meta-regression variance truncation ($\hat{\sigma}^2_0 = 0.0165 \to \hat{\sigma}^2_1 < 0.0001$) across regime-collinear clusters and cross-checks within-cluster `C03` longitudinal slopes ($10\text{–}60\text{ min}$).
5. **Cochrane §10.5.2 Baseline-Imbalance Suite**: Compares primary change-score entry of baseline-imbalanced parallel RCT `C04` against final-value-only ($k = 4$), raw unadjusted final-value, and $\text{SD}_{\text{post}}$-standardized sensitivity models.

---

## 1-Command Reproduction

From the repository root:

```bash
# 1. Run the generalized CLI engine on the benchmark dataset
Rscript skills/meta-analysis/scripts/multilevel_reml_cr2.R \
  --input examples/crd420261633890-multilevel-benchmark/data/extracted_vagal_primary.csv \
  --output examples/crd420261633890-multilevel-benchmark/outputs/cli_quick_check.json \
  --r-xo 0.60 --rho 0.60 --group-col paradigm --time-col time_min

# 2. Or run the full 25-model stratified & sensitivity benchmark script
cd examples/crd420261633890-multilevel-benchmark
Rscript scripts/run_benchmark_reml.R
```
