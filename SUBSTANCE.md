# Substance

Stage 13, 1 Dec 2026. Numbers are from the sealed extension run, checked by separately implemented local validation and a clean rerun, unless a line names another source.

## What an expert learns

On AttributedQA with 10 strata, stratified PPI's interval at 50 human labels is 22.3 percent narrower than PPI++'s while its root mean squared error is the same (0.0493 for both, averaged over 18 systems), so at 5 labels per stratum the extra narrowness comes from the variance estimate, and the part backed by a lower error grows with the labels per stratum, to an 11.4 percent lower error against a 13.1 percent narrower interval at 500 labels.

## Strongest objection

The design is not the paper's. The paper draws labels without replacement from a fixed pool of 3,000 rows, 1,000 of them labeled, and never has a known target. This study draws labels and scores with replacement from each system's 1,000 labeled answers, so the coverage it reports might reflect its own sampling scheme. The published form of the interval was also inferred from Figure 2 rather than taken from the authors' code, which was not released.

What the evidence says about it:

- The mechanism is present under the paper's own design. In the width reproduction, which follows the paper's pool design on RTR-10, 4.8 of the 10 strata on average held labels that all agree at n = 50 (BASELINE_FIDELITY.md, Verdict), against 4.77 for RTR-10 under this study's design. A stratum like that gets a fitted lambda_k of 0 and a variance estimate of exactly zero, with or without replacement.
- The stated width is almost the same in both designs. For RTR-10 at n = 50 the published-form interval averages 0.1552 wide under the paper's design (`results/baseline/run-001/summary.json`) and 0.1561 under this study's design, where the RMSE of its estimate is 0.0533.
- Sampling without replacement changes the true spread little at this size. Each stratum of the paper's pool holds 89 to 119 labeled rows (`results/exposure-ledger.md`), and drawing 5 of M rows without replacement multiplies the variance of their mean by (M - 5)/(M - 1), which is 0.955 to 0.966, a reduction of 3 to 5 percent. Granting the larger reduction in full, the calibration ratio for RTR-10 under the paper's design would be about 0.1552 / (3.92 x 0.0533 x 0.977) = 0.76, where 0.977 is the square root of 0.955, against 0.948 for PPI++ on RTR-10 under this study's design. This is arithmetic, not a run.
- The main alternative reading of the unstated choices, lambda_k clipped to [0, 1], covers 89.6 percent at n = 50 on the cohort but does not reproduce the published widths (46 of 60 within 3.0 points).

What would settle it: the variant that draws labels without replacement from each system's 1,000 labeled answers and keeps the rest as the unlabeled pool, with the target still known. It is proposed and unrun; no code exists yet (FINDINGS.md, Unrun). The authors' own implementation would also settle the inferred form.

A second objection is that the result is expected: the paper says its guarantees are asymptotic, and survey statistics already names variance estimation as the main source of undercoverage for stratified proportions (Franco, Little, Louis and Slud 2019, cited in GAP.md). The paper's Figure 2 reports its largest width gains at its smallest n, with no coverage or RMSE. This study measures how much of the gain is precision on 18 systems (none at n = 50), shows that it becomes precision as strata fill, and finds that none of the three small-sample remedies it tested gives an interval at n = 50 that both covers 93.5 percent and stays narrower than PPI++.

## Auditor verdict

Accept, 1 Dec 2026, by a separate auditing agent that did not build the package. Re-checked after the site's colour change, which touched no claim, result or page text.

- The question is one the paper leaves open: it reports interval widths only, with no coverage and no RMSE.
- The answer comes from a design fixed and sealed before the run: 18 systems, a PPI++ control on the same draws, a primary endpoint with a stated target, a separately implemented validation and a clean rerun on the same machine.
- The effect is large against its uncertainty. The mean gap is 0.214 over 18 of 18 systems (95 percent t interval 0.204 to 0.223), and every system lies between 0.171 and 0.239.
- The mechanism (strata whose labels all agree, so their variance estimate is zero) also appears under the paper's own sampling design: 4.8 of 10 strata on average at n = 50 in the width reproduction.
- The study is thinnest on the objection above. The without-replacement variant that would settle it is proposed and unrun, and the published form was inferred from Figure 2 because no code was released. Both are stated next to the coverage results, so neither is grounds to park the study.

I recomputed the numbers in this file from their sources: `BASELINE_FIDELITY.md` line 101, `results/baseline/run-001/summary.json`, `results/exposure-ledger.md` (labeled rows per stratum) and `results/extension/analysis-001/per_system.json`.
