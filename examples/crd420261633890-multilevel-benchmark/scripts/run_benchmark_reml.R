suppressPackageStartupMessages({
  library(metafor)
  library(clubSandwich)
  library(dplyr)
  library(jsonlite)
})

cat("R version:", R.version.string, "\n")
cat("metafor:", as.character(packageVersion("metafor")),
    "| clubSandwich:", as.character(packageVersion("clubSandwich")), "\n\n")

dat <- read.csv("data/extracted_vagal_primary.csv", stringsAsFactors = FALSE)

calc_hedges_g <- function(df, r_xo = 0.60) {
  df %>%
    mutate(
      df_d = ifelse(design == "Crossover", n_e - 1, n_e + n_c - 2),
      J = 1 - 3 / (4 * df_d - 1),
      sdp = ifelse(
        design == "Crossover",
        sqrt((sd_e^2 + sd_c^2) / 2),
        sqrt(((n_e - 1) * sd_e^2 + (n_c - 1) * sd_c^2) / df_d)
      ),
      yi = J * (m_e - m_c) / sdp,
      vi = ifelse(
        design == "Crossover",
        (J^2) * (2 * (1 - r_xo) / n_e + (yi^2) / (2 * n_e)),
        (J^2) * ((n_e + n_c) / (n_e * n_c) + (yi^2) / (2 * (n_e + n_c)))
      ),
      sei = sqrt(vi),
      ci_lb_i = yi - qnorm(0.975) * sei,
      ci_ub_i = yi + qnorm(0.975) * sei,
      obs_id = paste0(cluster_id, "_", row_number())
    )
}

fit_stratum <- function(df_sub, rho = 0.60, tag = "") {
  k_cl <- length(unique(df_sub$cluster_id))
  m_es <- nrow(df_sub)
  V <- impute_covariance_matrix(vi = df_sub$vi, cluster = df_sub$cluster_id, r = rho)
  if (k_cl == 1) {
    mod <- rma.mv(
      yi = yi, V = V,
      random = ~ 1 | obs_id,
      method = "REML", test = "z", data = df_sub
    )
    sigma2_L3 <- 0.0
    sigma2_L2 <- as.numeric(mod$sigma2[1])
    model_df  <- NA_real_
  } else if (m_es == k_cl) {
    mod <- rma.mv(
      yi = yi, V = V,
      random = ~ 1 | cluster_id,
      method = "REML", test = "t", dfs = "contain", data = df_sub
    )
    sigma2_L3 <- as.numeric(mod$sigma2[1])
    sigma2_L2 <- 0.0
    model_df  <- as.numeric(mod$ddf[1])
  } else {
    mod <- rma.mv(
      yi = yi, V = V,
      random = ~ 1 | cluster_id / obs_id,
      method = "REML", test = "t", dfs = "contain", data = df_sub
    )
    sigma2_L3 <- as.numeric(mod$sigma2[1])
    sigma2_L2 <- as.numeric(mod$sigma2[2])
    model_df  <- as.numeric(mod$ddf[1])
  }

  # Cheung (2014) typical sampling variance
  W <- diag(1 / df_sub$vi, nrow = m_es)
  X <- model.matrix(mod)
  P <- W - W %*% X %*% solve(t(X) %*% W %*% X) %*% t(X) %*% W
  v_typ <- (mod$k - 1) / sum(diag(P))
  tot_var <- sigma2_L2 + sigma2_L3 + v_typ
  i2_l2 <- 100 * sigma2_L2 / tot_var
  i2_l3 <- 100 * sigma2_L3 / tot_var
  i2_tot <- 100 * (sigma2_L2 + sigma2_L3) / tot_var

  # 95% Prediction Interval (when k >= 3)
  pi_lb <- NA_real_
  pi_ub <- NA_real_
  if (k_cl >= 3) {
    pr <- predict(mod)
    pi_lb <- as.numeric(pr$pi.lb)
    pi_ub <- as.numeric(pr$pi.ub)
  }

  # CR2 cluster-robust inference (when k >= 2)
  cr2_se <- NA_real_; cr2_df <- NA_real_; cr2_p <- NA_real_; cr2_lb <- NA_real_; cr2_ub <- NA_real_; cr2_tcrit <- NA_real_
  if (k_cl >= 2) {
    ct <- tryCatch(coef_test(mod, vcov = "CR2", cluster = df_sub$cluster_id), error = function(e) NULL)
    if (!is.null(ct)) {
      cr2_se    <- as.numeric(ct$SE[1])
      cr2_df    <- as.numeric(ct$df_Satt[1])
      cr2_p     <- as.numeric(ct$p_Satt[1])
      cr2_tcrit <- qt(0.975, df = cr2_df)
      cr2_lb    <- as.numeric(mod$b) - cr2_tcrit * cr2_se
      cr2_ub    <- as.numeric(mod$b) + cr2_tcrit * cr2_se
    }
  }

  # Exact model row weights (%)
  wts <- tryCatch(as.numeric(weights(mod, type = "rowsum")), error = function(e) rep(NA_real_, m_es))
  if (length(wts) != m_es || any(is.na(wts))) {
    M <- solve(mod$M)
    w_raw <- rowSums(M)
    wts <- 100 * w_raw / sum(w_raw)
  }

  cat(sprintf(
    "[%-46s] k=%d, m=%2d | g=%+.2f [%+.2f, %+.2f] (SE=%.3f, df=%s), p=%.4f | PI=[%s, %s] | sig2=(L2=%.4f, L3=%.4f) | I2=%.1f%% (L2=%.1f%%, L3=%.1f%%) | CR2: SE=%.3f, df=%.2f, 95%%CI=[%s, %s], p=%s\n",
    tag, k_cl, m_es,
    as.numeric(mod$b), mod$ci.lb, mod$ci.ub, as.numeric(mod$se),
    ifelse(is.na(model_df), "Inf", sprintf("%.0f", model_df)), mod$pval,
    ifelse(is.na(pi_lb), "NA", sprintf("%+.2f", pi_lb)),
    ifelse(is.na(pi_ub), "NA", sprintf("%+.2f", pi_ub)),
    sigma2_L2, sigma2_L3, i2_tot, i2_l2, i2_l3,
    ifelse(is.na(cr2_se), NA, cr2_se),
    ifelse(is.na(cr2_df), NA, cr2_df),
    ifelse(is.na(cr2_lb), "NA", sprintf("%+.2f", cr2_lb)),
    ifelse(is.na(cr2_ub), "NA", sprintf("%+.2f", cr2_ub)),
    ifelse(is.na(cr2_p), "NA", sprintf("%.4f", cr2_p))
  ))

  list(
    tag = tag, k = k_cl, m = m_es,
    g = as.numeric(mod$b), se = as.numeric(mod$se), model_df = model_df,
    ci_lb = as.numeric(mod$ci.lb), ci_ub = as.numeric(mod$ci.ub),
    pval = as.numeric(mod$pval),
    pi_lb = pi_lb, pi_ub = pi_ub,
    sigma2_L2 = sigma2_L2, sigma2_L3 = sigma2_L3,
    i2_l2 = i2_l2, i2_l3 = i2_l3, i2_tot = i2_tot,
    cr2_se = cr2_se, cr2_df = cr2_df, cr2_tcrit = cr2_tcrit,
    cr2_lb = cr2_lb, cr2_ub = cr2_ub, cr2_p = cr2_p,
    weights_pct = wts,
    rows = df_sub %>% mutate(weight_pct = wts) %>%
      select(cluster_id, study_label, design, paradigm, timing_group, bml_pct, temp_rec, time_min, metric, scale_type, n_e, n_c, yi, vi, sei, ci_lb_i, ci_ub_i, weight_pct, verify_flag)
  )
}

es <- calc_hedges_g(dat, r_xo = 0.60)
results <- list()

cat("=== 1. PRIMARY & STRATIFIED PARADIGM A MODELS (r = 0.60, rho = 0.60) ===\n")
results$pa_primary        <- fit_stratum(filter(es, paradigm == "A"), 0.60, "Paradigm A: Primary All")
results$pa_per_ex         <- fit_stratum(filter(es, paradigm == "A", timing_group == "per_ex"), 0.60, "Paradigm A: Per-Exercise Only (C03, C06)")
results$pa_post_ex        <- fit_stratum(filter(es, paradigm == "A", timing_group == "post_ex"), 0.60, "Paradigm A: Post-Exercise Only (C01, C02, C04)")
results$pa_thermoneutral  <- fit_stratum(filter(es, paradigm == "A", temp_rec <= 26), 0.60, "Paradigm A: Thermoneutral (18-26 C)")
results$pa_heat40         <- fit_stratum(filter(es, paradigm == "A", temp_rec > 26), 0.60, "Paradigm A: Persistent 40 C Heat (C06)")
results$pa_early_5_10     <- fit_stratum(filter(es, paradigm == "A", time_min <= 10), 0.60, "Paradigm A: Early Window (5-10 min)")
results$pa_mid_ext_tn     <- fit_stratum(filter(es, paradigm == "A", time_min >= 30, temp_rec <= 26), 0.60, "Paradigm A: Mid/Extended (30-240 min, <=26 C)")
results$pa_bml_ge2        <- fit_stratum(filter(es, paradigm == "A", bml_pct >= 2.0), 0.60, "Paradigm A: BML >= 2.0% Only")
results$pa_bml_lt1        <- fit_stratum(filter(es, paradigm == "A", bml_pct < 1.0), 0.60, "Paradigm A: BML < 1.0% Water Bolus Only")
results$pa_randomized     <- fit_stratum(filter(es, paradigm == "A", randomized == TRUE), 0.60, "Paradigm A: Strictly Randomized Only")
results$pa_final_only     <- fit_stratum(filter(es, paradigm == "A", scale_type == "final"), 0.60, "Paradigm A: Final-Value Only (Excl. C04)")
results$pa_tn_final_only  <- fit_stratum(filter(es, paradigm == "A", temp_rec <= 26, scale_type == "final"), 0.60, "Paradigm A: Thermoneutral Final-Only")

cat("\n=== 2. PARADIGM A WEIGHT BREAKDOWN BY REGIME ===\n")
pa_rows <- results$pa_primary$rows
print(pa_rows %>% group_by(timing_group, bml_lt1 = bml_pct < 1.0, heat40 = temp_rec > 26) %>%
      summarise(k = n_distinct(cluster_id), m = n(), total_weight = sum(weight_pct), .groups = "drop"))

cat("\n=== 3. PARADIGM A ADDITIONAL SENSITIVITY CHECKS ===\n")
es_r40 <- calc_hedges_g(dat, r_xo = 0.40)
es_r80 <- calc_hedges_g(dat, r_xo = 0.80)
results$pa_r40 <- fit_stratum(filter(es_r40, paradigm == "A"), 0.40, "Paradigm A: r = 0.40, rho = 0.40")
results$pa_r80 <- fit_stratum(filter(es_r80, paradigm == "A"), 0.80, "Paradigm A: r = 0.80, rho = 0.80")
results$pa_rho40_only <- fit_stratum(filter(es, paradigm == "A"), 0.40, "Paradigm A: r_xo = 0.60, rho = 0.40")
results$pa_rho80_only <- fit_stratum(filter(es, paradigm == "A"), 0.80, "Paradigm A: r_xo = 0.60, rho = 0.80")

# 3b. C04 Raw unadjusted final T2 values (RG 38.6 +/- 14.0 vs DG 42.4 +/- 15.7)
dat_c04_final <- dat
idx_c04 <- which(dat_c04_final$cluster_id == "C04")
dat_c04_final$m_e[idx_c04] <- 38.60; dat_c04_final$sd_e[idx_c04] <- 14.00
dat_c04_final$m_c[idx_c04] <- 42.40; dat_c04_final$sd_c[idx_c04] <- 15.70
dat_c04_final$scale_type[idx_c04] <- "final"; dat_c04_final$metric[idx_c04] <- "RMSSD"
es_c04_final <- calc_hedges_g(dat_c04_final, r_xo = 0.60)
cat(sprintf("  C04 unadjusted T2 final g = %+.2f [%+.2f, %+.2f]\n",
            es_c04_final$yi[idx_c04], es_c04_final$ci_lb_i[idx_c04], es_c04_final$ci_ub_i[idx_c04]))
results$pa_c04_rawfinal <- fit_stratum(filter(es_c04_final, paradigm == "A"), 0.60, "Paradigm A: C04 Unadjusted Raw T2 Final")

# 3c. C04 Morris post-SD standardized change (Delta / SD_post_pooled)
es_c04_morris <- es
sd_post_c04 <- sqrt((14.0^2 + 15.7^2) / 2)
J_c04 <- 1 - 3 / (4 * 12 - 1)
g_morris <- J_c04 * ((-9.0) - (-22.6)) / sd_post_c04
v_morris <- (J_c04^2) * (14 / 49 + g_morris^2 / 28)
es_c04_morris$yi[idx_c04] <- g_morris
es_c04_morris$vi[idx_c04] <- v_morris
cat(sprintf("  C04 Morris post-SD standardized change g = %+.2f\n", g_morris))
results$pa_c04_morris <- fit_stratum(filter(es_c04_morris, paradigm == "A"), 0.60, "Paradigm A: C04 Post-SD Standardized Change")

# 3d. Substituting verified published SD1 (9.4 +/- 5.9 vs 6.0 +/- 3.9 ms) for C02
dat_c02_sd1 <- dat
idx_c02 <- which(dat_c02_sd1$cluster_id == "C02")
dat_c02_sd1$m_e[idx_c02] <- 9.40; dat_c02_sd1$sd_e[idx_c02] <- 5.90
dat_c02_sd1$m_c[idx_c02] <- 6.00; dat_c02_sd1$sd_c[idx_c02] <- 3.90
dat_c02_sd1$metric[idx_c02] <- "SD1"
es_c02_sd1 <- calc_hedges_g(dat_c02_sd1, r_xo = 0.60)
results$pa_c02_sd1 <- fit_stratum(filter(es_c02_sd1, paradigm == "A"), 0.60, "Paradigm A: C02 Verified SD1 Substituted")
results$pa_tn_c02_sd1 <- fit_stratum(filter(es_c02_sd1, paradigm == "A", temp_rec <= 26), 0.60, "Paradigm A Thermoneutral: C02 Verified SD1")

# 3e. Secondary Spectral HF / lnHF pooling (Paradigm A)
hf_ver <- data.frame(
  cluster_id = c("C02", "C03"),
  study_label = c("Pecanha et al. (2014) [lnHF]", "Moreno et al. (2016) [Water 60m HF]"),
  design = c("Crossover", "Crossover"),
  paradigm = c("A", "A"),
  timing_group = c("post_ex", "per_ex"),
  bml_pct = c(0.6, 2.0), temp_rec = c(18.6, 26.0), time_min = c(10, 60),
  metric = c("lnHF", "HF"), scale_type = c("final", "final"),
  n_e = c(12, 31), m_e = c(3.6, 699.29), sd_e = c(1.4, 699.66),
  n_c = c(12, 31), m_c = c(2.4, 285.51), sd_c = c(1.3, 392.27),
  verify_flag = c("VERIFIED_TEXT", "VERIFIED_MORENO2016_PDF"),
  stringsAsFactors = FALSE
)
es_hf_ver <- calc_hedges_g(hf_ver, r_xo = 0.60)
results$pa_hf_verified <- fit_stratum(es_hf_ver, 0.60, "Paradigm A Secondary: Verified Spectral HF (k=2)")

cat("\n=== 4. PRIMARY & STRATIFIED PARADIGM B MODELS (r = 0.60, rho = 0.60) ===\n")
results$pb_primary       <- fit_stratum(filter(es, paradigm == "B"), 0.60, "Paradigm B: Primary All Active Comparators")
results$pb_formulations  <- fit_stratum(filter(es, paradigm == "B", cluster_id != "C08"), 0.60, "Paradigm B: Modified Formulations Only (C03,C05,C07)")
results$pb_randomized    <- fit_stratum(filter(es, paradigm == "B", randomized == TRUE), 0.60, "Paradigm B: Strictly Randomized Only (C05,C07,C08)")
results$pb_acute_10_120  <- fit_stratum(filter(es, paradigm == "B", time_min <= 120), 0.60, "Paradigm B: Acute/Intermediate (10-120 min)")
results$pb_r40           <- fit_stratum(filter(es_r40, paradigm == "B"), 0.40, "Paradigm B: r = 0.40, rho = 0.40")
results$pb_r80           <- fit_stratum(filter(es_r80, paradigm == "B"), 0.80, "Paradigm B: r = 0.80, rho = 0.80")

# Paradigm B sensitivity: C07 change-score & C08 change-from-baseline
dat_pb_chg <- dat
idx_c07 <- which(dat_pb_chg$cluster_id == "C07")
dat_pb_chg$m_e[idx_c07] <- -0.40; dat_pb_chg$sd_e[idx_c07] <- 0.44
dat_pb_chg$m_c[idx_c07] <- -0.30; dat_pb_chg$sd_c[idx_c07] <- 0.42
idx_c08 <- which(dat_pb_chg$cluster_id == "C08")
dat_pb_chg$m_e[idx_c08] <- -0.07; dat_pb_chg$sd_e[idx_c08] <- 0.738
dat_pb_chg$m_c[idx_c08] <-  0.05; dat_pb_chg$sd_c[idx_c08] <- 0.696
es_pb_chg <- calc_hedges_g(dat_pb_chg, r_xo = 0.60)
results$pb_c07c08_change <- fit_stratum(filter(es_pb_chg, paradigm == "B"), 0.60, "Paradigm B: Sensitivity C07/C08 Change Scores")

cat("\n=== 5. EXPLORATORY LOG-TIME META-REGRESSION & SMALL-SAMPLE DIAGNOSTICS ===\n")
run_metareg <- function(df_sub, label) {
  df_sub <- df_sub %>% mutate(log_t = log(time_min))
  k_cl <- length(unique(df_sub$cluster_id))
  m_es <- nrow(df_sub)
  V <- impute_covariance_matrix(vi = df_sub$vi, cluster = df_sub$cluster_id, r = 0.60)
  if (k_cl == 1) {
    m0 <- rma.mv(yi, V, random = ~ 1 | obs_id, method = "REML", test = "t", dfs = "contain",
                 control = list(optimizer = "optim", optmethod = "BFGS"), data = df_sub)
    m1 <- rma.mv(yi, V, mods = ~ log_t, random = ~ 1 | obs_id, method = "REML", test = "t", dfs = "contain",
                 control = list(optimizer = "optim", optmethod = "BFGS"), data = df_sub)
    s2_L3_0 <- 0.0; s2_L2_0 <- as.numeric(m0$sigma2[1])
    s2_L3_1 <- 0.0; s2_L2_1 <- as.numeric(m1$sigma2[1])
  } else {
    m0 <- rma.mv(yi, V, random = ~ 1 | cluster_id / obs_id, method = "REML", test = "t", dfs = "contain",
                 control = list(optimizer = "optim", optmethod = "BFGS"), data = df_sub)
    m1 <- rma.mv(yi, V, mods = ~ log_t, random = ~ 1 | cluster_id / obs_id, method = "REML", test = "t", dfs = "contain",
                 control = list(optimizer = "optim", optmethod = "BFGS"), data = df_sub)
    s2_L3_0 <- as.numeric(m0$sigma2[1]); s2_L2_0 <- as.numeric(m0$sigma2[2])
    s2_L3_1 <- as.numeric(m1$sigma2[1]); s2_L2_1 <- as.numeric(m1$sigma2[2])
  }
  model_df_slope <- if (!is.null(m1$ddf) && length(m1$ddf) >= 2) as.numeric(m1$ddf[2]) else as.numeric(m1$ddf[1])

  cr2_se_slope <- NA_real_; cr2_df_slope <- NA_real_; cr2_p_slope <- NA_real_
  cr2_lb_slope <- NA_real_; cr2_ub_slope <- NA_real_
  if (k_cl >= 2) {
    ct1 <- tryCatch(coef_test(m1, vcov = "CR2", cluster = df_sub$cluster_id), error = function(e) NULL)
    if (!is.null(ct1)) {
      cr2_se_slope <- as.numeric(ct1$SE[2])
      cr2_df_slope <- as.numeric(ct1$df_Satt[2])
      cr2_p_slope  <- as.numeric(ct1$p_Satt[2])
      tc <- qt(0.975, df = cr2_df_slope)
      cr2_lb_slope <- as.numeric(m1$b[2]) - tc * cr2_se_slope
      cr2_ub_slope <- as.numeric(m1$b[2]) + tc * cr2_se_slope
    }
  }
  v0 <- sum(m0$sigma2); v1 <- sum(m1$sigma2)
  r2_marg <- if (v0 > 0) max(0, 1 - v1 / v0) else NA_real_
  boundary_collapse <- (v1 < 1e-6)
  cat(sprintf("[%s] k=%d, m=%d | intercept=%+.3f, slope(ln min)=%+.3f [%+.3f, %+.3f] (SE=%.3f, model_df=%.0f, p=%.4f) | CR2: SE=%s, df=%s, 95%%CI=[%s, %s], p=%s | sigma2_0=%.4f -> sigma2_1=%.4f (L2=%.4f, L3=%.4f, collapse=%s)\n",
              label, k_cl, m_es, as.numeric(m1$b[1]), as.numeric(m1$b[2]), m1$ci.lb[2], m1$ci.ub[2],
              as.numeric(m1$se[2]), model_df_slope, m1$pval[2],
              ifelse(is.na(cr2_se_slope), "NA", sprintf("%.3f", cr2_se_slope)),
              ifelse(is.na(cr2_df_slope), "NA", sprintf("%.2f", cr2_df_slope)),
              ifelse(is.na(cr2_lb_slope), "NA", sprintf("%+.3f", cr2_lb_slope)),
              ifelse(is.na(cr2_ub_slope), "NA", sprintf("%+.3f", cr2_ub_slope)),
              ifelse(is.na(cr2_p_slope), "NA", sprintf("%.4f", cr2_p_slope)),
              v0, v1, s2_L2_1, s2_L3_1, boundary_collapse))
  list(label = label, k = k_cl, m = m_es,
       intercept = as.numeric(m1$b[1]), slope = as.numeric(m1$b[2]),
       se = as.numeric(m1$se[2]), model_df = model_df_slope,
       ci_lb = as.numeric(m1$ci.lb[2]), ci_ub = as.numeric(m1$ci.ub[2]),
       pval = as.numeric(m1$pval[2]),
       cr2_se = cr2_se_slope, cr2_df = cr2_df_slope,
       cr2_ci_lb = cr2_lb_slope, cr2_ci_ub = cr2_ub_slope, cr2_pval = cr2_p_slope,
       sigma2_null = v0, sigma2_mod = v1,
       sigma2_L2_null = s2_L2_0, sigma2_L3_null = s2_L3_0,
       sigma2_L2_mod = s2_L2_1, sigma2_L3_mod = s2_L3_1,
       boundary_collapse = boundary_collapse, r2_marg = r2_marg)
}
results$metareg_pa_all      <- run_metareg(filter(es, paradigm == "A"), "Paradigm A All (k=5, m=11)")
results$metareg_pa_tn       <- run_metareg(filter(es, paradigm == "A", temp_rec <= 26), "Paradigm A Thermoneutral (k=4, m=9)")
results$metareg_pa_tn_noc04 <- run_metareg(filter(es, paradigm == "A", temp_rec <= 26, cluster_id != "C04"), "Thermoneutral Excl. 240-min C04 (k=3, m=8; 10-60 min)")
results$metareg_c03_within  <- run_metareg(filter(es, paradigm == "A", cluster_id == "C03"), "Within-Cluster C03 Only (k=1, m=6; 10-60 min fixed regime)")

cat("\n=== 6. MATIAS ET AL. (2019) 120-MIN %FR PAIRED MEAN DIFFERENCE (CORRECTED SD) ===\n")
N_mat <- 26
sd_mw <- 44 * sqrt(N_mat) / 10
sd_ct <- 46 * sqrt(N_mat) / 10
md_fr <- 52.3 - 52.4
for (r_p in c(0.40, 0.60, 0.80)) {
  sd_diff <- sqrt(sd_mw^2 + sd_ct^2 - 2 * r_p * sd_mw * sd_ct)
  se_diff <- sd_diff / sqrt(N_mat)
  tcrit <- qt(0.975, df = N_mat - 1)
  cat(sprintf("  Matias %%FR (SD=%.1f%% vs %.1f%%, r=%.2f): MD = %+.2f%% [%+.2f%%, %+.2f%%] (SE=%.2f%%)\n",
              sd_mw, sd_ct, r_p, md_fr, md_fr - tcrit * se_diff, md_fr + tcrit * se_diff, se_diff))
}

cat("\n=== 7. INDIVIDUAL CONTRAST TABLE (PARADIGM A & B) ===\n")
ind_tbl <- bind_rows(results$pa_primary$rows, results$pb_primary$rows) %>%
  mutate(across(c(yi, ci_lb_i, ci_ub_i, weight_pct), ~ round(.x, 2))) %>%
  select(paradigm, cluster_id, study_label, metric, time_min, n_e, n_c, yi, ci_lb_i, ci_ub_i, weight_pct, verify_flag)
print(as.data.frame(ind_tbl), row.names = FALSE)
cat(sprintf("Sum of Paradigm A weights: %.2f%% | Sum of Paradigm B weights: %.2f%%\n",
            sum(results$pa_primary$rows$weight_pct), sum(results$pb_primary$rows$weight_pct)))

write_json(results, "outputs/meta_rerun_results.json", pretty = TRUE, auto_unbox = TRUE, na = "null")
cat("\nSaved outputs/meta_rerun_results.json\n")
