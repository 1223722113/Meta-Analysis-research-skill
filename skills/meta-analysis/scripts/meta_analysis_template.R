# ==============================================================================
# meta_analysis_template.R
# Reproducible Continuous-Outcome Meta-Analysis Pipeline (`meta` / `metafor`)
# ==============================================================================
# Required packages: tidyverse, meta, metafor

suppressPackageStartupMessages({
  library(tidyverse)
  library(meta)
})

# 1. Load verified extraction table
# Expected columns: study_id, n_int, mean_int, sd_int, n_ctrl, mean_ctrl, sd_ctrl
data_path <- "data/extracted/meta_data_verified.csv"
df <- read_csv(data_path, show_col_types = FALSE)

# 2. Random-Effects Meta-Analysis (Hedges' g SMD, REML estimator, Hartung-Knapp)
m_res <- metacont(
  n.e        = n_int,
  mean.e     = mean_int,
  sd.e       = sd_int,
  n.c        = n_ctrl,
  mean.c     = mean_ctrl,
  sd.c       = sd_ctrl,
  studlab    = study_id,
  data       = df,
  sm         = "SMD",
  method.smd = "Hedges",
  common     = FALSE,
  random     = TRUE,
  method.tau = "REML",
  hakn       = TRUE,
  prediction = TRUE,
  title      = "Random-Effects Meta-Analysis"
)

cat("=== Meta-Analysis Summary ===\n")
print(summary(m_res))

# 3. Export Forest Plot (300 DPI)
dir.create("outputs", showWarnings = FALSE, recursive = TRUE)
png("outputs/forest_plot.png", width = 2800, height = 1800, res = 300)
forest(
  m_res,
  sortvar       = TE,
  prediction    = TRUE,
  print.tau2    = TRUE,
  print.I2      = TRUE,
  leftlabs      = c("Study", "N", "Mean", "SD", "N", "Mean", "SD")
)
dev.off()

# 4. Funnel Plot & Egger's Test (only run Egger's test if k >= 10)
png("outputs/funnel_plot.png", width = 2000, height = 1800, res = 300)
funnel(m_res, studlab = TRUE)
dev.off()

if (m_res$k >= 10) {
  cat("\n=== Egger's Regression Test for Funnel Plot Asymmetry ===\n")
  print(metabias(m_res, method.bias = "linreg"))
} else {
  cat("\n[INFO] k < 10: Egger's test skipped per Cochrane Handbook guidance.\n")
}

# 5. Leave-One-Out Sensitivity Analysis
cat("\n=== Leave-One-Out Sensitivity Analysis ===\n")
loo <- metainf(m_res, pooled = "random")
print(loo)
