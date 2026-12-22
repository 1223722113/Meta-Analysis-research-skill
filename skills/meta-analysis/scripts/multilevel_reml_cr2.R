#!/usr/bin/env Rscript
# ==============================================================================
# multilevel_reml_cr2.R
# Generalized Three-Level REML + CR2 Satterthwaite Meta-Analysis CLI Engine
# ==============================================================================
# Required packages: metafor, clubSandwich, dplyr, jsonlite
#
# Expected CSV columns:
#   cluster_id, study_label, design ("Parallel" | "Crossover"),
#   n_e, m_e, sd_e, n_c, m_c, sd_c
# Optional columns:
#   paradigm / group column (via --group-col), time_min (for --moderator-log-time)
#
# Usage:
#   Rscript multilevel_reml_cr2.R \
#     --input data/extracted_vagal_primary.csv \
#     --output outputs/multilevel_results.json \
#     --r-xo 0.60 --rho 0.60 --group-col paradigm
# ==============================================================================

suppressPackageStartupMessages({
  library(metafor)
  library(clubSandwich)
  library(dplyr)
  library(jsonlite)
})

parse_cli_args <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  opts <- list(
    input = NULL,
    output = "outputs/multilevel_results.json",
    r_xo = 0.60,
    rho = 0.60,
    group_col = NULL,
    time_col = NULL
  )
  i <- 1
  while (i <= length(args)) {
    flag <- args[i]
    val <- if (i + 1 <= length(args)) args[i + 1] else NULL
    if (flag == "--input") { opts$input <- val; i <- i + 2 }
    else if (flag == "--output") { opts$output <- val; i <- i + 2 }
    else if (flag == "--r-xo") { opts$r_xo <- as.numeric(val); i <- i + 2 }
    else if (flag == "--rho") { opts$rho <- as.numeric(val); i <- i + 2 }
    else if (flag == "--group-col") { opts$group_col <- val; i <- i + 2 }
    else if (flag == "--time-col") { opts$time_col <- val; i <- i + 2 }
    else { stop(paste("Unknown CLI argument:", flag)) }
  }
  if (is.null(opts$input) || !file.exists(opts$input)) {
    stop("Required --input CSV path is missing or does not exist.")
  }
  opts
}

calc_hedges_g <- function(df, r_xo = 0.60) {
  req_cols <- c("cluster_id", "study_label", "design", "n_e", "m_e", "sd_e", "n_c", "m_c", "sd_c")
  missing_cols <- setdiff(req_cols, names(df))
  if (length(missing_cols) > 0) {
    stop(paste("Missing required CSV columns:", paste(missing_cols, collapse = ", ")))
  }
  df %>%
    mutate(
      is_xo = tolower(design) == "crossover",
      df_d = ifelse(is_xo, n_e - 1, n_e + n_c - 2),
      J = 1 - 3 / (4 * df_d - 1),
      sdp = ifelse(
        is_xo,
        sqrt((sd_e^2 + sd_c^2) / 2),
        sqrt(((n_e - 1) * sd_e^2 + (n_c - 1) * sd_c^2) / df_d)
      ),
      yi = J * (m_e - m_c) / sdp,
      vi = ifelse(
        is_xo,
        (J^2) * (2 * (1 - r_xo) / n_e + (yi^2) / (2 * n_e)),
        (J^2) * ((n_e + n_c) / (n_e * n_c) + (yi^2) / (2 * (n_e + n_c)))
      ),
      sei = sqrt(vi),
      ci_lb_i = yi - qnorm(0.975) * sei,
      ci_ub_i = yi + qnorm(0.975) * sei,
      obs_id = paste0(cluster_id, "_", row_number())
    )
}

fit_multilevel_stratum <- function(df_sub, rho = 0.60, tag = "Overall") {
  k_cl <- length(unique(df_sub$cluster_id))
  m_es <- nrow(df_sub)
  V <- metafor::vcalc(vi = vi, cluster = cluster_id, obs = obs_id, data = df_sub, rho = rho)

  if (k_cl == 1) {
    mod <- rma.mv(yi = yi, V = V, random = ~ 1 | obs_id, method = "REML", test = "z", data = df_sub)
    sigma2_L3 <- 0.0; sigma2_L2 <- as.numeric(mod$sigma2[1]); model_df <- NA_real_
  } else if (m_es == k_cl) {
    mod <- rma.mv(yi = yi, V = V, random = ~ 1 | cluster_id, method = "REML", test = "t", dfs = "contain", data = df_sub)
    sigma2_L3 <- as.numeric(mod$sigma2[1]); sigma2_L2 <- 0.0; model_df <- as.numeric(mod$ddf[1])
  } else {
    mod <- rma.mv(yi = yi, V = V, random = ~ 1 | cluster_id / obs_id, method = "REML", test = "t", dfs = "contain", data = df_sub)
    sigma2_L3 <- as.numeric(mod$sigma2[1]); sigma2_L2 <- as.numeric(mod$sigma2[2]); model_df <- as.numeric(mod$ddf[1])
  }

  # Cheung (2014) projection-matrix typical sampling variance
  W <- diag(1 / df_sub$vi, nrow = m_es)
  X <- model.matrix(mod)
  P <- W - W %*% X %*% solve(t(X) %*% W %*% X) %*% t(X) %*% W
  v_typ <- (mod$k - 1) / sum(diag(P))
  tot_var <- sigma2_L2 + sigma2_L3 + v_typ
  i2_l2 <- 100 * sigma2_L2 / tot_var
  i2_l3 <- 100 * sigma2_L3 / tot_var
  i2_tot <- 100 * (sigma2_L2 + sigma2_L3) / tot_var

  pi_lb <- NA_real_; pi_ub <- NA_real_
  if (k_cl >= 3) {
    pr <- predict(mod)
    pi_lb <- as.numeric(pr$pi.lb); pi_ub <- as.numeric(pr$pi.ub)
  }

  cr2_se <- NA_real_; cr2_df <- NA_real_; cr2_p <- NA_real_
  cr2_lb <- NA_real_; cr2_ub <- NA_real_; cr2_under_df4 <- NA
  primary_ci_source <- "model_t"
  if (k_cl >= 2) {
    ct <- tryCatch(coef_test(mod, vcov = "CR2", cluster = df_sub$cluster_id), error = function(e) NULL)
    if (!is.null(ct)) {
      cr2_se <- as.numeric(ct$SE[1])
      cr2_df <- as.numeric(ct$df_Satt[1])
      cr2_p  <- as.numeric(ct$p_Satt[1])
      tcrit  <- qt(0.975, df = cr2_df)
      cr2_lb <- as.numeric(mod$b) - tcrit * cr2_se
      cr2_ub <- as.numeric(mod$b) + tcrit * cr2_se
      cr2_under_df4 <- (cr2_df < 4.0)
      model_width <- as.numeric(mod$ci.ub) - as.numeric(mod$ci.lb)
      cr2_width   <- cr2_ub - cr2_lb
      # Tipton (2015) & Pustejovsky & Tipton (2022) conservative small-sample rule
      if (!cr2_under_df4 || cr2_width >= model_width) {
        primary_ci_source <- "CR2_Satterthwaite"
      } else {
        primary_ci_source <- "model_t_wider_guard_dfSatt_lt_4"
      }
    }
  }

  wts <- tryCatch(as.numeric(weights(mod, type = "rowsum")), error = function(e) rep(NA_real_, m_es))
  if (length(wts) != m_es || any(is.na(wts))) {
    M <- solve(mod$M); w_raw <- rowSums(M); wts <- 100 * w_raw / sum(w_raw)
  }

  list(
    tag = tag, k = k_cl, m = m_es,
    g = as.numeric(mod$b), se = as.numeric(mod$se), model_df = model_df,
    ci_lb = as.numeric(mod$ci.lb), ci_ub = as.numeric(mod$ci.ub), pval = as.numeric(mod$pval),
    pi_lb = pi_lb, pi_ub = pi_ub,
    sigma2_L2 = sigma2_L2, sigma2_L3 = sigma2_L3,
    i2_l2 = i2_l2, i2_l3 = i2_l3, i2_tot = i2_tot,
    cr2_se = cr2_se, cr2_df = cr2_df, cr2_lb = cr2_lb, cr2_ub = cr2_ub, cr2_p = cr2_p,
    cr2_df_lt_4 = cr2_under_df4, recommended_primary_ci = primary_ci_source,
    rows = df_sub %>% select(-is_xo) %>% mutate(weight_pct = wts)
  )
}

fit_log_time_metareg <- function(df_sub, time_col, rho = 0.60, tag = "LogTime_MetaReg") {
  df_sub$log_mod <- log(as.numeric(df_sub[[time_col]]))
  k_cl <- length(unique(df_sub$cluster_id))
  m_es <- nrow(df_sub)
  V <- metafor::vcalc(vi = vi, cluster = cluster_id, obs = obs_id, data = df_sub, rho = rho)
  ctrl <- list(optimizer = "optim", optmethod = "BFGS")
  if (k_cl == 1) {
    m0 <- rma.mv(yi, V, random = ~ 1 | obs_id, method = "REML", test = "t", dfs = "contain", control = ctrl, data = df_sub)
    m1 <- rma.mv(yi, V, mods = ~ log_mod, random = ~ 1 | obs_id, method = "REML", test = "t", dfs = "contain", control = ctrl, data = df_sub)
  } else {
    m0 <- rma.mv(yi, V, random = ~ 1 | cluster_id / obs_id, method = "REML", test = "t", dfs = "contain", control = ctrl, data = df_sub)
    m1 <- rma.mv(yi, V, mods = ~ log_mod, random = ~ 1 | cluster_id / obs_id, method = "REML", test = "t", dfs = "contain", control = ctrl, data = df_sub)
  }
  v0 <- sum(m0$sigma2); v1 <- sum(m1$sigma2)
  boundary_collapse <- (v1 < 1e-6)
  cr2_df_slope <- NA_real_; cr2_p_slope <- NA_real_
  if (k_cl >= 2) {
    ct1 <- tryCatch(coef_test(m1, vcov = "CR2", cluster = df_sub$cluster_id), error = function(e) NULL)
    if (!is.null(ct1)) {
      cr2_df_slope <- as.numeric(ct1$df_Satt[2])
      cr2_p_slope  <- as.numeric(ct1$p_Satt[2])
    }
  }
  list(
    tag = tag, k = k_cl, m = m_es,
    intercept = as.numeric(m1$b[1]), slope = as.numeric(m1$b[2]),
    ci_lb = as.numeric(m1$ci.lb[2]), ci_ub = as.numeric(m1$ci.ub[2]),
    pval = as.numeric(m1$pval[2]), cr2_df = cr2_df_slope, cr2_pval = cr2_p_slope,
    sigma2_null = v0, sigma2_mod = v1,
    reml_zero_boundary_collapse = boundary_collapse,
    overfitting_warning = (k_cl <= 5 || boundary_collapse)
  )
}

opts <- parse_cli_args()
raw_df <- read.csv(opts$input, stringsAsFactors = FALSE)
es_df  <- calc_hedges_g(raw_df, r_xo = opts$r_xo)

out <- list(
  metadata = list(
    r_version = R.version.string,
    metafor_version = as.character(packageVersion("metafor")),
    clubSandwich_version = as.character(packageVersion("clubSandwich")),
    r_xo = opts$r_xo,
    rho = opts$rho
  ),
  strata = list()
)

if (!is.null(opts$group_col) && opts$group_col %in% names(es_df)) {
  for (gval in unique(es_df[[opts$group_col]])) {
    sub <- es_df[es_df[[opts$group_col]] == gval, , drop = FALSE]
    key <- paste0("group_", gval)
    out$strata[[key]] <- fit_multilevel_stratum(sub, rho = opts$rho, tag = paste(opts$group_col, "=", gval))
    if (!is.null(opts$time_col) && opts$time_col %in% names(sub) && nrow(sub) >= 4) {
      out$strata[[paste0(key, "_log_time_metareg")]] <- fit_log_time_metareg(sub, opts$time_col, rho = opts$rho)
    }
  }
} else {
  out$strata$overall <- fit_multilevel_stratum(es_df, rho = opts$rho, tag = "Overall")
  if (!is.null(opts$time_col) && opts$time_col %in% names(es_df) && nrow(es_df) >= 4) {
    out$strata$overall_log_time_metareg <- fit_log_time_metareg(es_df, opts$time_col, rho = opts$rho)
  }
}

dir.create(dirname(opts$output), showWarnings = FALSE, recursive = TRUE)
write_json(out, opts$output, pretty = TRUE, auto_unbox = TRUE, na = "null")
cat(sprintf("Success! Multilevel REML + CR2 results written to: %s\n", opts$output))
