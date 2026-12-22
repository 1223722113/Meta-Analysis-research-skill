# Three-Level REML & Small-Sample CR2 Statistical Reference

Methodological and implementation rules for synthesizing dependent effect sizes (longitudinal recovery time points, multiple intervention arms sharing a control group, or multi-endpoint hierarchies) in `R` using `metafor` and `clubSandwich`.

---

## 1. Small-Sample Hedges' $g$ for Parallel vs. Crossover Trials

Ensure parallel-group and repeated-measures crossover variances are computed appropriately before constructing the block-diagonal sampling covariance matrix:

- **Parallel two-arm RCT** ($df_d = n_E + n_C - 2$, small-sample correction $J = 1 - \frac{3}{4 df_d - 1}$):
  $$SD_{\text{pooled}} = \sqrt{\frac{(n_E - 1) SD_E^2 + (n_C - 1) SD_C^2}{n_E + n_C - 2}}, \quad g = J \frac{M_E - M_C}{SD_{\text{pooled}}}$$
  $$v_i = J^2 \left( \frac{n_E + n_C}{n_E n_C} + \frac{g^2}{2 (n_E + n_C)} \right)$$

- **Paired repeated-measures crossover** ($df_d = n - 1$, imputed within-subject correlation $r_{\text{xo}} = 0.60$, mandatory sensitivity checks at $r_{\text{xo}} = 0.40$ and $0.80$):
  $$SD_{\text{avg}} = \sqrt{\frac{SD_E^2 + SD_C^2}{2}}, \quad g = J \frac{M_E - M_C}{SD_{\text{avg}}}$$
  $$v_i = J^2 \left( \frac{2 (1 - r_{\text{xo}})}{n} + \frac{g^2}{2 n} \right)$$

---

## 2. Three-Level REML & Block-Diagonal Sampling Covariance

When clusters ($k$) contribute multiple dependent contrasts ($m > k$):

1. Construct a block-diagonal sampling covariance matrix $\mathbf{V}$ assuming within-cluster sampling correlation $\rho = 0.60$ (sensitivity $\rho \in \{0.40, 0.80\}$):
   ```r
   V <- clubSandwich::impute_covariance_matrix(vi = df$vi, cluster = df$cluster_id, r = 0.60)
   ```
2. Fit a three-level restricted maximum likelihood (REML) model with containment $t$-distribution degrees of freedom:
   ```r
   mod <- metafor::rma.mv(
     yi = yi, V = V,
     random = ~ 1 | cluster_id / obs_id,
     method = "REML", test = "t", dfs = "contain", data = df
   )
   ```
   *(Fallback rules: if $m = k$, drop `obs_id` and fit `random = ~ 1 | cluster_id`; if $k = 1$, fit `random = ~ 1 | obs_id` with `test = "z"`.)*
3. Partition Level-2 within-cluster ($\sigma^2_{\text{within}}$, $I^2_{\text{level2}}$) and Level-3 between-cluster ($\sigma^2_{\text{between}}$, $I^2_{\text{level3}}$) heterogeneity using Cheung's (2014) projection-matrix typical sampling variance:
   $$\mathbf{P} = \mathbf{W} - \mathbf{W}\mathbf{X}(\mathbf{X}^\top \mathbf{W} \mathbf{X})^{-1}\mathbf{X}^\top \mathbf{W}, \quad v_{\text{typ}} = \frac{m - 1}{\operatorname{tr}(\mathbf{P})}$$

---

## 3. Why `CR2` Intervals Can Narrow Artificially When $df_{\text{Satt}} < 4$

Apply `clubSandwich::coef_test(mod, vcov = "CR2", cluster = df$cluster_id)` as a small-sample sensitivity check for all $k \ge 2$ models, **always reporting exact model $df$ and Satterthwaite $df_{\text{Satt}}$ side-by-side**.

- **Diagnostic Trap**: When $k$ is very small ($k = 2\text{–}4$), $\hat{\sigma}^2_{\text{between}} = 0$, and empirical cluster-level weighted means happen to align tightly, the empirical sandwich standard error ($\text{SE}_{\text{CR2}}$) can drop to $30\%\text{–}45\%$ of the model-based SE—outweighing the Satterthwaite critical-value penalty $t_{0.975, df_{\text{Satt}}}$ and yielding a **narrower** 95% CI than the parametric REML $t$-interval.
- **Inference Rule (Tipton 2015; Pustejovsky & Tipton 2022)**: Methodological simulation studies show that CR2 tests and CIs can under-cover nominal $\alpha = 0.05$ whenever $df_{\text{Satt}} < 4$. Therefore:
  - Whenever $df_{\text{Satt}} < 4$, **anchor primary statistical inference conservatively to the wider of the model-based $t$-CI and the CR2 Satterthwaite CI**, and explain the empirical residual alignment transparently in the text and table footnotes.

---

## 4. Small-$k$ Meta-Regression Overfitting & REML Zero-Boundary Collapse

Fitting continuous moderators (e.g., `mods = ~ log(time_min)`) across $k \le 5$ clusters frequently drives total REML random-effects variance from $\hat{\sigma}^2_0 > 0$ onto the zero non-negativity boundary ($\hat{\sigma}^2_1 < 10^{-6}$).

- **Never report `pseudo-R² = 100.0%`** in this scenario. Statistical reviewers rightly critique zero-boundary truncation across $k = 4\text{–}5$ clusters (especially across unobserved time gaps or regime-collinear clusters) as small-sample variance collapse/overfitting rather than 100% explained biological heterogeneity.
- **Required Reporting**:
  1. Label small-$k$ meta-regressions strictly as **exploratory descriptive diagnostics**.
  2. Report $\hat{\sigma}^2_0 \to \hat{\sigma}^2_1$, model $df$, CR2 $df_{\text{Satt}}$, and any unobserved moderator data gaps directly.
  3. Run leave-extreme-cluster-out and within-cluster longitudinal trajectory checks under a constant experimental regime.

---

## 5. Baseline Imbalance in Small Parallel RCTs (Cochrane Handbook §10.5.2)

Prioritize post-intervention final values to maintain a consistent $\text{SD}_{\text{post}}$ denominator across studies. If a small parallel RCT exhibits severe baseline randomization imbalance (>20% baseline difference that reverses raw final-value polarity relative to statistically significant group $\times$ time change scores) and is entered via change-from-baseline $\Delta$, always execute **three mandatory scale-sensitivity models**:
1. Excluding the change-score trial (strictly final-value trials only);
2. Substituting raw unadjusted post-intervention final values; and
3. Standardizing the mean change difference by pooled $\text{SD}_{\text{post}}$.
