# Baseline fidelity

Stage 6, 1 Dec 2026. The sections Reported, Ours and Tolerance were written before any interval was computed on AttributedQA data. A copy of this file as it stood then is kept at `results/baseline/BASELINE_FIDELITY.prerun.md`, with its sha256 in `results/baseline/prerun.sha256`.

## Reported

The panel reproduced here is the row "Attributed QA, Best Retrieve-then-Read" of Figure 2 (page 9 of arXiv 2406.04291v2): K = 10 equal-mass strata on the autorater score, alpha = 0.05, 1,000 trials for each n, n from 50 to 525. The row plots mean interval width (left), percent reduction in width against the classical interval (middle) and effective sample size (right). It reports no coverage and no RMSE.

The values below were read off the figure's embedded raster by `scripts/digitize_figure2.py`. The script finds the axes from the tick marks, follows the exact line colours and masks the legends. Its output is `results/baseline/published-figure2-attributedqa.json` (sha256 `c81214ba04ca4b32a7e5c1de57d7a10669ffa20a22e2e84b5ef54ed1ee78593f`). One pixel is 0.057 percentage point in the middle panel and 0.00035 width units in the left panel, and the line centre is found to about 2 pixels, so the reading error is about 0.1 point for reductions and 0.001 for widths. The by-eye readings in GAP.md (23.5, 39.5 and 46 at n = 50; 19.3, 26.7 and 29.6 near n = 525) agree with these to within 0.3 point.

| n | Classical width | Reduction, PPI++ | Reduction, StratPPI prop. | Reduction, StratPPI heur. |
|---:|---:|---:|---:|---:|
| 50 | 0.2597 | 23.4 | 39.5 | 46.2 |
| 75 | 0.2141 | 23.1 | 36.7 | 41.0 |
| 100 | 0.1857 | 22.7 | 33.1 | 37.4 |
| 125 | 0.1663 | 22.5 | 30.8 | 36.3 |
| 150 | 0.1519 | 22.3 | 30.7 | 35.1 |
| 175 | 0.1407 | 22.1 | 30.9 | 34.4 |
| 200 | 0.1316 | 21.9 | 29.6 | 33.6 |
| 225 | 0.1242 | 21.7 | 28.4 | 33.1 |
| 250 | 0.1178 | 21.4 | 28.8 | 32.7 |
| 275 | 0.1123 | 21.2 | 29.0 | 32.0 |
| 300 | 0.1075 | 21.0 | 28.3 | 31.5 |
| 325 | 0.1034 | 20.9 | 27.7 | 31.3 |
| 350 | 0.0996 | 20.7 | 27.9 | 31.2 |
| 375 | 0.0962 | 20.5 | 28.1 | 30.9 |
| 400 | 0.0932 | 20.2 | 27.6 | 30.7 |
| 425 | 0.0904 | 20.0 | 27.1 | 30.5 |
| 450 | 0.0879 | 19.8 | 27.3 | 30.1 |
| 475 | 0.0856 | 19.6 | 27.6 | 29.9 |
| 500 | 0.0834 | 19.4 | 27.1 | 29.8 |
| 525 | 0.0814 | 19.3 | 26.7 | 29.6 |

Reductions are in percent. The published curves are Monte Carlo means over 1,000 trials and are not smooth: the proportional curve moves by up to 1.2 points between neighbouring values of n (30.9 at 175, 29.6 at 200, 28.4 at 225).

## Ours

Mode R2, an independent reimplementation. The same as in the paper: the system (RTR-10, the retrieve-then-read system with 65.5 percent human-rated attribution in Bohnet et al. Table 1; GAP.md gives the identification), the autorater score (`nli_score`, the T5-11B AutoAIS entailment score), the 1,000 human labels, K = 10, alpha = 0.05, 1,000 trials for each n, the grid of n from 50 to 525 in steps of 25, the four methods, and the reduction formula 100 x (W_classical - W_method) / W_classical.

The paper leaves the following open. The primary configuration P is fixed here. The variants run in the same job, on the same random draws wherever the allocation is the same.

1. Unlabeled pool. The paper says "1000 human labels and 3000 autorater labels", and the released file has 3,610 rows for RTR-10, 2,610 of them unlabeled. P keeps all 1,000 labeled rows plus 2,000 unlabeled rows drawn once with seed 4291 from the 2,610, a pool of 3,000 rows. Variant V-pool uses all 3,610 rows.
2. Strata. The cut points are the deciles of `nli_score` over the whole pool (`numpy.quantile`, linear interpolation), computed once and never recut. A score equal to a cut point goes to the upper stratum. The weight w_k is stratum k's share of the pool.
3. Labeled draws. For StratPPI, n_k labeled rows are drawn without replacement from the labeled rows of stratum k. Every other pool row of the stratum, including labeled rows with their labels hidden, forms its unlabeled sample, so N_k is the stratum's pool count minus n_k. This follows Section 5.2, which builds the unlabeled set by joining "the remaining labeled data", with the labels set aside, to "any unlabeled data available". For classical and PPI++, n rows are drawn without replacement from the 1,000 labeled rows and the other 3,000 - n pool rows (3,610 - n under V-pool) are unlabeled. Classical and PPI++ share each trial's draw.
4. Allocation. Proportional: n_k from n x w_k. Heuristic: n_k from n x w_k sigma_k / sum_j(w_j sigma_j), with sigma_k^2 = mean(f(1 - f)) + var(f) over all pool rows of stratum k (eq. 63 with lambda_k = 1, divisor equal to the stratum's pool count), computed once from scores only. Rounding is by largest remainder, so the n_k add up to n. P requires at least 1 label per stratum, taking units from the stratum with the most; variant V-min2 requires 2. If an n_k would exceed the stratum's labeled rows, the excess moves one unit at a time to the stratum with the largest unmet share.
5. Classical and PPI++ come from `ppi_py` 0.2.3: `classical_mean_ci` and `ppi_mean_ci` with their defaults (lambda tuned and clipped to [0, 1], divisor n for the standard deviations, normal quantile). Its mean code is byte-identical to commit 3d1f0c6, which stage 3 read, and does the same arithmetic as 0.2.2, the release that was current when the paper was written (FEASIBILITY.md).
6. StratPPI follows Algorithm 1 with the Hessian equal to 1, written to match `ppi_py`'s PPI++ inside each stratum. lambda_k = Cov(Y, f) / ((1 + n_k/N_k) Var(f)), with the covariance over the n_k labeled rows (divisor n_k) and the variance over all n_k + N_k scores (divisor n_k + N_k - 1), clipped to [0, 1], and 0 when the score variance is 0. The estimate is sum_k w_k [lambda_k mean(f~_k) + mean(Y_k - lambda_k f_k)], its variance is sum_k w_k^2 [lambda_k^2 var(f~_k)/N_k + var(Y_k - lambda_k f_k)/n_k] with divisors N_k and n_k (the NumPy default, as in Appendix B's `np.var` and in `ppi_py`), and the interval is the estimate plus or minus z_0.975 times the square root of the variance. The plus sign in Algorithm 1 line 11 is read as the minus of Theorem 2. Variant V-ddof1 uses divisors n_k - 1 and N_k - 1 in both variance terms with at least 2 labels per stratum, as GLIDE does. Variant V-noclip leaves lambda_k unclipped.
7. Reduction. The primary figure is the mean over trials of the per-trial reduction, pairing trial t of a method with trial t of the classical interval; a 16/84 band like the published one needs per-trial values. The job also reports 100 x (1 - mean width / mean classical width).
8. Seeds. NumPy PCG64 streams from SeedSequence(4291), keyed by n, design, pool and the minimum labels per stratum. The paper's seeds are unknown.

Not reproduced: the effective sample size panel (a transform of the widths), the Seahorse and Galaxy rows, and anything that needs the truth. Under this design the target is the mean label of a 3,000-row pool in which 2,000 rows have no label, so coverage cannot be computed; stage 7 measures it under the extension's design.

## Tolerance

Stated before running.

- Data identity. The mean classical width at each of the 20 values of n is within 3 percent (relative) of the digitized classical width. A miss means the wrong system, label coding or n.
- Reproduction. A configuration is within tolerance if, for each of PPI++, StratPPI proportional and StratPPI heuristic, the primary reduction at each of the 20 values of n is within 3.0 percentage points of the digitized value: 60 comparisons, all of which must pass. The 3.0 points cover the reading error (about 0.1 point), our Monte Carlo error (expected standard error of a mean reduction under 0.3 point at n = 50, less at larger n), the trial noise in the published curves (neighbouring points move by up to 1.2 points) and the choices above that act mainly at large n (the pool size moves the PPI++ reduction by about 0.7 point at n = 525, from the arithmetic in GAP.md). The margin is still tight enough to separate divisor n_k from n_k - 1 at n = 50: with 5 labels per stratum the larger divisor multiplies the variance by 5/4, which alone turns a 39.5 percent reduction into about 32.4.
- Ordering. At every n the reproduced reductions keep the published order: heuristic above proportional above PPI++ above 0.

Decisions, fixed now:

- P within tolerance: P is the published form of StratPPI for the extension.
- P outside tolerance and a variant within it: that variant becomes the published form, the discrepancy is recorded here, and the choice goes into PROTOCOL.md before the seal.
- Classical or PPI++ outside tolerance in every configuration: the data or the system is wrong, and the package stops before the seal with a blocker.
- Only StratPPI outside tolerance in every configuration, and only at n of 100 or less: as IDEAS.md says, the question becomes which unstated choice the published small-n widths depend on, and the miss is part of the finding, under the sensitive-finding rule.
- Only StratPPI outside tolerance at larger n: the allocation and stratum code are checked first, and the outcome is recorded here either way.

## Verdict

Written after the run, below this line.
