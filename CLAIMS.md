# Claims

The site and the email may show only the sentences and numbers below, each with its evidence. `claims.json` holds the same 40 claims in machine-readable form. Each displayed number there has a check that recomputes it from the cited file, the cited files are pinned by sha256, and each evidence label has its own checks against the validation and rerun records.

```
python3 tools/check_claims.py
PYTHONDONTWRITEBYTECODE=1 environment/.venv/bin/python -m pytest tools/test_check_claims.py
```

On 1 Dec 2026 the first command gave "40 claims, 254 checks, 0 failing" and the second 14 passed: 13 planted errors, each rejected, and the shipped file passing. The checker also confirms that this file quotes every claim text verbatim and quotes nothing else.

## Rules for the site and the email

- Show a claim's text exactly. A new sentence or number needs a new claim in `claims.json`, with evidence and checks, before it is shown. Structural numbers, such as step numbers or a citation's year and arXiv id, go in `website/claims-allow.txt` instead.
- Placement. A first-screen claim may appear anywhere. A disclosure claim belongs in a disclosure. A methods-and-limits claim states the coverage of the published-form interval, or a value on RTR-10, the system in the paper's own figure: it appears only inside the methods and limits disclosure, next to the setup claims C25 to C28, and never in a headline, on the first screen or in an email subject line.
- Labels. "separately implemented local validation; clean rerun" means that a validator written by a separate agent recomputed the value from the raw trials, and that a clean rerun on the same machine reproduced those trials byte for byte. Neither step is independent replication (C40). "actual local execution" marks the width reproduction, which ran before the seal and was not revalidated. "locally frozen" marks design facts fixed in the sealed protocol.
- The stratified interval means StratPPI in the form that reproduces Figure 2, with K = 10 and proportional allocation, unless a claim says otherwise (C9).

## Claims for the first screen

`C1` first-screen, locally frozen. Evidence: PROTOCOL.md, Question; `results/extension/run-001/config.json` at `/n_grid/0` and the proportional allocations under `/systems`.

> On AttributedQA, how much of stratified PPI's narrower interval at 50 human labels is extra precision, and how much comes from variance estimates made on 5 labels per stratum?

`C2` first-screen, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/cohort.json` at `/descriptive/reductions/strat_prop|K=10|n=50` and the two `/descriptive/by_arm` entries at n = 50.

> At 50 human labels, averaged over 18 AttributedQA systems, the stratified interval is 22.3 percent narrower than PPI++'s, while the two estimates have the same root mean squared error to four decimals, 0.0493.

`C3` first-screen, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/reductions/strat_prop|K=10|n=500`.

> At 500 labels the stratified interval is 13.1 percent narrower than PPI++'s and its root mean squared error is 11.4 percent lower.

`C4` first-screen, separately implemented local validation; clean rerun. Evidence: PROTOCOL.md, Control; `cohort.json` at `/descriptive/by_arm`.

> The control, PPI++, uses the same number of human labels and of autorater scores (3,000 - n) without strata; at 50 labels its interval averages 0.1851 wide, against 0.1439 for the stratified one.

`C5` first-screen, separately implemented local validation; clean rerun. Evidence: PROTOCOL.md, Primary endpoint; `cohort.json` at `/primary`.

> The primary endpoint, fixed before the run, is PPI++'s width calibration ratio minus the stratified interval's at 50 labels: it averages 0.214 over 18 of 18 systems (95 percent t interval 0.204 to 0.223) and meets its target, a mean of at least 0.05 with a lower limit of at least 0.03.

`C6` first-screen, locally frozen. Evidence: PROTOCOL.md, Hypothesis; `config.json` at `/trials`.

> The width calibration ratio divides an interval's mean width by 2 x 1.96 times the root mean squared error of its estimates over the same 3,000 trials, so it is near 1 when the stated width matches the real spread.

`C7` first-screen, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/by_arm` and `/primary/per_system`.

> At 50 labels the ratio averages 0.957 for PPI++ and 0.744 for the stratified interval, and the gap lies between 0.171 and 0.239 on every one of the 18 systems.

`C8` first-screen, separately implemented local validation; clean rerun. The saved example. Evidence: `results/extension/analysis-001/per_system.json` at `/LLM-as-retriever`. This system's gap, 0.213, is the closest of the 18 to the cohort mean.

> On one system, LLM-as-retriever (human-rated attribution rate 0.46), the stratified interval at 50 labels averages 0.1395 wide and PPI++'s 0.1787, with root mean squared errors of 0.0481 and 0.0478.

## Extension disclosure

`C9` disclosure, locally frozen. Evidence: PROTOCOL.md, Arms; BASELINE_FIDELITY.md, Reported; `config.json` at `/k_main`.

> Unless stated otherwise, the stratified interval is StratPPI in the form that reproduces the paper's Figure 2, with K = 10 strata on the autorater score and the labels split evenly across them.

`C10` disclosure, locally frozen. Evidence: PROTOCOL.md, Design; `config.json` at `/unlabeled_total`, `/trials` and `/systems`.

> Each trial draws n human labels and 3,000 - n autorater scores with replacement from one system's 1,000 labeled answers, and each system has 3,000 trials for every method, n and K.

`C11` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/gap_by_n`.

> The gap shrinks as labels grow: 0.214 at n = 50, 0.149 at 75, 0.118 at 100, 0.078 at 150, 0.060 at 200, 0.042 at 300 and 0.019 at 500.

`C12` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/gap_by_n`; PROTOCOL.md, Equivalence margin for a tie.

> It meets the target from n = 50 to 200, is inconclusive at n = 300, and is a tie at n = 500, where its 90 percent interval, 0.013 to 0.025, lies inside the 0.03 margin.

`C13` disclosure, separately implemented local validation; clean rerun. Evidence: PROTOCOL.md, Method (the answer table); `cohort.json` at `/answer` and `/conditions`.

> The answer table fixed before the run gives "variance artifact": at 50 labels the extra narrowness comes from the variance estimate, and the estimates themselves are centred on the target.

`C14` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/remedies/strat_prop|k_cap|n=50`; PROTOCOL.md, Method.

> Capping the strata at K = 5 for 50 labels, the primary remedy, raises the stratified interval's coverage to 89.5 percent, short of the 93.5 percent bar, while keeping all of its precision gain over classical.

`C15` disclosure, separately implemented local validation; clean rerun. Evidence: PROTOCOL.md, Arms; `cohort.json` at `/remedies/strat_prop|welch|n=50`.

> Variance divisors of n_k - 1 with a Welch t quantile raise the stratified interval's coverage to 91.4 percent at 50 labels.

`C16` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/remedies/strat_prop|floor|n=50` and `/deployable_remedies_n50`.

> A per-stratum variance floor at the uniform-prior rate covers 97.7 percent at 50 labels and meets the protocol's deployable rule, but its interval averages 1.233 times PPI++'s width.

`C17` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/remedies`, all six entries at n = 50.

> No tested remedy reaches 93.5 percent coverage at 50 labels while staying narrower than PPI++, under either allocation.

`C18` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/reductions` for both intervals at n = 50.

> On the 18 systems under this study's design, the paper's own measure, width reduction against the classical interval, is 46.5 percent for the stratified interval and 31.2 percent for PPI++ at 50 labels, while both cut the root mean squared error by 28.7 percent.

`C19` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/k_sweep_n100`; `config.json` at `/k_sweep`.

> At 100 labels the stratified interval's ratio falls from 0.963 to 0.936, 0.868 and 0.754 as K rises from 2 to 5, 10 and 20, and it falls at every step on 16 of 18 systems.

`C20` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/holm_family/0` (H1); the heuristic allocations under `config.json` at `/systems`.

> Heuristic allocation, which gives the most confident strata as few as 1 label at n = 50, has a ratio 0.072 lower than proportional allocation on average (95 percent t interval 0.044 to 0.101).

`C21` disclosure, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/holm_family`; PROTOCOL.md, Secondary measures.

> All five secondary predictions fixed before the run held after Holm adjustment at a familywise level of 0.05.

## Methods and limits disclosure

C22 to C24 and C29 give coverage of the published-form interval or values on RTR-10. They stay inside this disclosure, beside the setup claims C25 to C28.

`C22` methods-and-limits, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/by_arm`; `per_system.json`, cohort systems.

> Under this study's design, the stratified interval in its published form covers the true rate in 84.4 percent of trials at 50 labels, averaged over the 18 systems (83.0 to 85.2 by system), against 93.5 percent for PPI++.

`C23` methods-and-limits, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/by_arm/strat_prop|K=10|n=50` and condition (d).

> Rebuilt around the same estimates with their true spread, that interval covers 95.1 percent, so the estimates are centred and the shortfall is in the stated width.

`C24` methods-and-limits, separately implemented local validation; clean rerun. Evidence: `per_system.json` at `/RTR-10`.

> On RTR-10, the system in the paper's own figure, the same design gives the stratified interval 85.1 percent coverage at 50 labels and PPI++ 93.0 percent.

`C25` methods-and-limits, locally frozen. Evidence: PROTOCOL.md, Design; BASELINE_FIDELITY.md, Reported and Ours.

> This study draws labels with replacement from each system's 1,000 labeled answers, so the true rate is known, while the paper draws them without replacement from a pool of 3,000 rows, 2,000 of which carry no human label, and reports interval widths only.

`C26` methods-and-limits, actual local execution. Evidence: GAP.md, Reproducible here; BASELINE_FIDELITY.md, Reported and Verdict.

> The paper does not state the variance divisor, the minimum labels per stratum or whether lambda_k is clipped to [0, 1], so this study used the combination that reproduces its Figure 2 widths.

`C27` methods-and-limits, separately implemented local validation; clean rerun. Evidence: GAP.md, Demonstrated and Weakness; `config.json` allocations; `cohort.json` at `/descriptive/by_arm/strat_prop|K=10|n=50/mean_zero_strata`.

> The paper states that its coverage guarantees are asymptotic; at 50 labels and 10 strata each stratum gets 5 labels, and on average 5.45 of the 10 strata drew labels that all agree, which sets that stratum's variance estimate to zero.

`C28` methods-and-limits, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/by_arm/strat_prop_clip|K=10|n=50`; `results/baseline/run-001/comparison.json` at `/P`; BASELINE_FIDELITY.md, Tolerance.

> Under the same design, clipping lambda_k, as the ppi_py library does for PPI++, gives 89.6 percent coverage at 50 labels, but that form misses the published widths: 46 of 60 reductions fall within 3.0 points.

`C29` methods-and-limits, separately implemented local validation; clean rerun. Evidence: `cohort.json` at `/descriptive/by_arm` at n = 500.

> At 500 labels, 50 per stratum, the stratified interval covers 94.3 percent and PPI++ 94.6 percent.

`C30` methods-and-limits, locally frozen. Evidence: PROTOCOL.md, Application and publication boundary; `cohort.json` at `/cohort`; `results/extension-validation.json` at `/checks/11`.

> These results cover AttributedQA with its AutoAIS autorater score, 18 systems answering the same 1,000 questions, n from 50 to 500 and K from 2 to 20; they say nothing about Seahorse, Galaxy, Chatbot Arena or other autoraters.

`C31` methods-and-limits, locally frozen. Evidence: PROTOCOL.md, Evaluation cohort; `results/exposure-ledger.md`, stage 2.

> The 18 systems were fixed by a rule before the run and nothing was computed on them before the seal, but their label counts and attribution rates had been seen, so they are not an unseen test set.

`C32` methods-and-limits, unrun. Evidence: PROTOCOL.md, Rerun tolerance; `results/rerun.json` at `/environment`. The commands are in FINDINGS.md under Unrun.

> Not yet run: a rerun on a second machine under the protocol's cross-platform tolerance.

`C33` methods-and-limits, proposed. Evidence: `config.json` at `/systems`. No code exists, so there is no command.

> A variant that draws labels without replacement from each system's 1,000 labeled answers, which would score the paper's kind of sampling against a known rate, is proposed and not yet written.

## Reproduction disclosure

`C34` disclosure, actual local execution. Evidence: `results/baseline/run-001/comparison.json` at `/V-noclip`; BASELINE_FIDELITY.md, Reported and Tolerance.

> An independent reimplementation of StratPPI, run on RTR-10 under the paper's own sampling design, reproduces all 60 width reductions in the paper's Figure 2 within 3.0 percentage points, the tolerance set before running, with a largest deviation of 1.4 points.

`C35` disclosure, actual local execution. Evidence: `comparison.json` at `/V-noclip/checks/20` to `/22`.

> At n = 50 it gives reductions of 23.8, 40.3 and 46.7 percent for PPI++ and the proportional and heuristic stratified intervals, against 23.4, 39.5 and 46.2 read from the figure.

`C36` disclosure, actual local execution. Evidence: `comparison.json` at `/V-noclip/checks`, the 20 classical width checks.

> Its classical interval widths match the figure within 0.37 percent at all 20 values of n.

## Evidence disclosure

`C37` disclosure, separately implemented local validation. Evidence: `results/extension-validation.json` at `/comparison_with_producer`, `/corruption_tests` and `/independence`.

> A validator written by a separate agent from the protocol and the raw trial files, importing none of the study code, recomputed 23,839 per-system values and 1,296 cohort values with 0 differences and rejected 21 of 21 planted corruptions.

`C38` disclosure, separately implemented local validation. Evidence: `results/extension-validation.json` at `/resimulation`.

> Its own simulation of all 19 systems at n = 50, with 2,000 trials and its own seeds, matched the run within 4 combined Monte Carlo standard errors on coverage and on the ratio for all 152 pairs of system and interval, 8 intervals per system.

`C39` disclosure, clean rerun. Evidence: `results/rerun.json` at `/environment`, `/hashes` and `/matched`.

> A clean rerun in a fresh environment built from the lockfile, with package caches disabled and the network denied, reproduced the trial files and per-system results byte for byte on the same machine.

`C40` disclosure, separately implemented local validation. Evidence: `results/extension-validation.json` at `/independence`.

> The validating agent had read the headline numbers before writing its checks, so the validation is separate context, not independent replication.

## Claims added for the site

Stage 14 added these for the two halves of the site. C41 to C43 describe the paper from GAP.md and the sealed design. C44 to C61 give each of the 18 cohort systems at 50 labels for the application, from `per_system.json` and the per-system gaps in `cohort.json`; they hold no coverage values and no RTR-10 values, so they may sit in the application disclosure.

`C41` first-screen, locally frozen. Evidence: `GAP.md#Demonstrated`; `PROTOCOL.md#Design`.

> The paper estimates a mean, such as the share of a QA system's answers that humans rate as attributable, from a small set of human labels and a large set scored by an autorater.

`C42` first-screen, locally frozen. Evidence: `GAP.md#Demonstrated`; `PROTOCOL.md#Design`.

> Its method, StratPPI, cuts the items into strata by autorater score, runs a power-tuned PPI estimate inside each stratum, and adds the stratum estimates with known weights, which the paper proves gives valid intervals as the sample grows.

`C43` disclosure, locally frozen. Evidence: `GAP.md#Demonstrated`; `PROTOCOL.md#Design`.

> On AttributedQA, the paper's Figure 2 uses K = 10 equal-mass strata on the autorater score and 1,000 human labels, and reports mean interval width and its reduction against the classical interval.

`C44` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/LLM-as-retriever`; `results/extension/analysis-001/cohort.json#/primary/per_system/LLM-as-retriever`; `results/extension/run-001/config.json#/n_grid`.

> On LLM-as-retriever (human-rated attribution rate 0.460), at 50 labels the width calibration ratio is 0.954 for PPI++ and 0.740 for the stratified interval, a gap of 0.213; the stratified interval averages 0.1395 wide and PPI++'s 0.1787, with root mean squared errors of 0.0481 and 0.0478.

`C45` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post+auto_ais_reranking`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post+auto_ais_reranking`; `results/extension/run-001/config.json#/n_grid`.

> On Post+auto_ais_reranking (human-rated attribution rate 0.590), at 50 labels the width calibration ratio is 0.953 for PPI++ and 0.744 for the stratified interval, a gap of 0.209; the stratified interval averages 0.1643 wide and PPI++'s 0.2121, with root mean squared errors of 0.0563 and 0.0568.

`C46` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-1`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-1`; `results/extension/run-001/config.json#/n_grid`.

> On Post-1 (human-rated attribution rate 0.478), at 50 labels the width calibration ratio is 0.934 for PPI++ and 0.755 for the stratified interval, a gap of 0.178; the stratified interval averages 0.1453 wide and PPI++'s 0.1855, with root mean squared errors of 0.0491 and 0.0507.

`C47` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-2`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-2`; `results/extension/run-001/config.json#/n_grid`.

> On Post-2 (human-rated attribution rate 0.491), at 50 labels the width calibration ratio is 0.954 for PPI++ and 0.758 for the stratified interval, a gap of 0.196; the stratified interval averages 0.1516 wide and PPI++'s 0.1920, with root mean squared errors of 0.0510 and 0.0513.

`C48` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-3`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-3`; `results/extension/run-001/config.json#/n_grid`.

> On Post-3 (human-rated attribution rate 0.469), at 50 labels the width calibration ratio is 0.975 for PPI++ and 0.737 for the stratified interval, a gap of 0.238; the stratified interval averages 0.1430 wide and PPI++'s 0.1849, with root mean squared errors of 0.0495 and 0.0484.

`C49` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-4`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-4`; `results/extension/run-001/config.json#/n_grid`.

> On Post-4 (human-rated attribution rate 0.486), at 50 labels the width calibration ratio is 0.960 for PPI++ and 0.741 for the stratified interval, a gap of 0.219; the stratified interval averages 0.1470 wide and PPI++'s 0.1885, with root mean squared errors of 0.0506 and 0.0501.

`C50` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-5`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-5`; `results/extension/run-001/config.json#/n_grid`.

> On Post-5 (human-rated attribution rate 0.494), at 50 labels the width calibration ratio is 0.965 for PPI++ and 0.726 for the stratified interval, a gap of 0.239; the stratified interval averages 0.1287 wide and PPI++'s 0.1623, with root mean squared errors of 0.0452 and 0.0429.

`C51` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-6`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-6`; `results/extension/run-001/config.json#/n_grid`.

> On Post-6 (human-rated attribution rate 0.556), at 50 labels the width calibration ratio is 0.960 for PPI++ and 0.737 for the stratified interval, a gap of 0.223; the stratified interval averages 0.1507 wide and PPI++'s 0.1913, with root mean squared errors of 0.0522 and 0.0509.

`C52` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-7`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-7`; `results/extension/run-001/config.json#/n_grid`.

> On Post-7 (human-rated attribution rate 0.474), at 50 labels the width calibration ratio is 0.984 for PPI++ and 0.746 for the stratified interval, a gap of 0.239; the stratified interval averages 0.1255 wide and PPI++'s 0.1631, with root mean squared errors of 0.0429 and 0.0423.

`C53` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/Post-8`; `results/extension/analysis-001/cohort.json#/primary/per_system/Post-8`; `results/extension/run-001/config.json#/n_grid`.

> On Post-8 (human-rated attribution rate 0.519), at 50 labels the width calibration ratio is 0.943 for PPI++ and 0.729 for the stratified interval, a gap of 0.215; the stratified interval averages 0.1449 wide and PPI++'s 0.1827, with root mean squared errors of 0.0507 and 0.0494.

`C54` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR+auto_ais_reranking`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR+auto_ais_reranking`; `results/extension/run-001/config.json#/n_grid`.

> On RTR+auto_ais_reranking (human-rated attribution rate 0.714), at 50 labels the width calibration ratio is 0.952 for PPI++ and 0.722 for the stratified interval, a gap of 0.230; the stratified interval averages 0.1589 wide and PPI++'s 0.2047, with root mean squared errors of 0.0561 and 0.0548.

`C55` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-11`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-11`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-11 (human-rated attribution rate 0.510), at 50 labels the width calibration ratio is 0.960 for PPI++ and 0.736 for the stratified interval, a gap of 0.224; the stratified interval averages 0.1345 wide and PPI++'s 0.1784, with root mean squared errors of 0.0466 and 0.0474.

`C56` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-12`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-12`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-12 (human-rated attribution rate 0.633), at 50 labels the width calibration ratio is 0.969 for PPI++ and 0.752 for the stratified interval, a gap of 0.217; the stratified interval averages 0.1538 wide and PPI++'s 0.1955, with root mean squared errors of 0.0522 and 0.0515.

`C57` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-2`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-2`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-2 (human-rated attribution rate 0.260), at 50 labels the width calibration ratio is 0.919 for PPI++ and 0.748 for the stratified interval, a gap of 0.171; the stratified interval averages 0.1131 wide and PPI++'s 0.1462, with root mean squared errors of 0.0386 and 0.0406.

`C58` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-4`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-4`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-4 (human-rated attribution rate 0.485), at 50 labels the width calibration ratio is 0.966 for PPI++ and 0.756 for the stratified interval, a gap of 0.210; the stratified interval averages 0.1446 wide and PPI++'s 0.1923, with root mean squared errors of 0.0488 and 0.0508.

`C59` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-6`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-6`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-6 (human-rated attribution rate 0.538), at 50 labels the width calibration ratio is 0.966 for PPI++ and 0.753 for the stratified interval, a gap of 0.213; the stratified interval averages 0.1442 wide and PPI++'s 0.1857, with root mean squared errors of 0.0489 and 0.0491.

`C60` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-8`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-8`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-8 (human-rated attribution rate 0.600), at 50 labels the width calibration ratio is 0.963 for PPI++ and 0.755 for the stratified interval, a gap of 0.207; the stratified interval averages 0.1529 wide and PPI++'s 0.1969, with root mean squared errors of 0.0517 and 0.0522.

`C61` disclosure, separately implemented local validation; clean rerun. Evidence: `results/extension/analysis-001/per_system.json#/RTR-9`; `results/extension/analysis-001/cohort.json#/primary/per_system/RTR-9`; `results/extension/run-001/config.json#/n_grid`.

> On RTR-9 (human-rated attribution rate 0.587), at 50 labels the width calibration ratio is 0.957 for PPI++ and 0.755 for the stratified interval, a gap of 0.203; the stratified interval averages 0.1474 wide and PPI++'s 0.1919, with root mean squared errors of 0.0498 and 0.0511.
