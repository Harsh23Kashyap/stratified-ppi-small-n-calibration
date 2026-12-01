# Stratified PPI at small label counts on AttributedQA

An independent study of "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation" (NeurIPS 2024, arXiv 2406.04291); not affiliated with or endorsed by its authors.

Built by Harsh Kashyap.

## What this is

The paper estimates a mean, such as the share of a QA system's answers that humans rate as attributable, from a small set of human labels and a large set scored by an autorater. Its method, StratPPI, cuts the items into strata by autorater score, runs a power-tuned PPI estimate inside each stratum, and adds the stratum estimates with known weights. The paper released no code. This package reimplements the method, reproduces the paper's AttributedQA widths, and runs one sealed extension on 18 AttributedQA systems.

## The question

On AttributedQA, how much of stratified PPI's narrower interval at 50 human labels is extra precision, and how much comes from variance estimates made on 5 labels per stratum?

## The finding

- At 50 human labels, averaged over 18 AttributedQA systems, the stratified interval is 22.3 percent narrower than PPI++'s, while the two estimates have the same root mean squared error to four decimals, 0.0493.
- The control, PPI++, uses the same number of human labels and of autorater scores (3,000 - n) without strata; at 50 labels its interval averages 0.1851 wide, against 0.1439 for the stratified one.
- The primary endpoint, fixed before the run, is PPI++'s width calibration ratio (mean width over 2 x 1.96 x RMSE) minus the stratified interval's at 50 labels. It averages 0.214 over 18 of 18 systems (95 percent t interval 0.204 to 0.223) and meets its target, a mean of at least 0.05 with a lower limit of at least 0.03. The ratio averages 0.957 for PPI++ and 0.744 for the stratified interval.
- At 500 labels the stratified interval is 13.1 percent narrower than PPI++'s and its root mean squared error is 11.4 percent lower, so the gain becomes precision as strata fill.
- No tested remedy (a cap on K, an n_k - 1 divisor with a Welch t, a uniform-prior variance floor) reaches 93.5 percent coverage at 50 labels while staying narrower than PPI++.

Every sentence and number meant for the site is in `CLAIMS.md` and `claims.json`; `python3 tools/check_claims.py` recomputes each one from the result files.

## What was reproduced, extended and built

- Reproduced (actual local execution): an independent reimplementation of StratPPI, run on RTR-10 under the paper's own sampling design, gives all 60 width reductions in the paper's Figure 2 within 3.0 percentage points, the tolerance set before running (`BASELINE_FIDELITY.md`).
- Extended and measured (separately implemented local validation; clean rerun): the sealed protocol in `PROTOCOL.md`, run on 18 systems plus RTR-10 at n from 50 to 500, 3,000 trials per system, method, n and K (`FINDINGS.md`).
- Built (locally QA checked): a static site in `website/` with the result, a gauge for the 18-system mean, an explorer to compare one system with another or with the mean, and a JSON export with its own checker. `PROTOCOL.md` (Application and publication boundary) names a labelling-budget planner as the application. The site ships this explorer instead, which also replays saved results and computes nothing live. The planner is not built.

## Install and run

Requirements: uv and CPython 3.13 (macOS arm64 was used), Node.js with npm for the site.

```
uv sync --frozen --no-build --project environment
curl -L -o ratings.zip https://github.com/google-research-datasets/Attributed-QA/raw/main/ratings.zip
shasum -a 256 ratings.zip   # ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4
environment/.venv/bin/python -m pytest
```

The study scripts expect the zip at `../../cache/attributed-qa/ratings.zip` relative to the package root. The full run, the validator and the rerun:

- Extension: the three commands under Unrun in `PROTOCOL.md` (extraction, run of about 30 minutes, analysis of about 2 minutes). They refuse to start unless the seal in `results/freeze.json` checks out, and they write only new folders.
- Validator: `environment/.venv/bin/python validate/validate_extension.py --out <new path>.json` (see `validate/README.md`). It imports none of the study code.
- Rerun: the commands in `results/rerun.json`, then `validate/compare_rerun.py`.
- Claims and export checks (standard library only): `python3 tools/check_claims.py` and `python3 tools/check_export.py qa/exports/stratppi-comparison-llm-as-retriever-vs-rtr-12.json --self-test`.

Site:

```
cd website
npm ci
npm run build      # writes public/data.json from the validated results, type-checks, builds dist/
npm run check      # projection check against claims.json and results/
npm run preview    # serves dist/ on 127.0.0.1
```

`SITE_BASE` sets the base path (default `./`).

## Evidence labels

Each claim carries one or more of: `actual local execution` (the width reproduction), `separately implemented local validation` (a validator written by a separate agent from the protocol and raw trials), `clean rerun` (a fresh environment from the lockfile on the same machine, byte-identical results), `locally frozen` (design facts fixed before the run), `locally QA checked` (the site), `proposed` and `unrun`. The validating agent had read the headline numbers before writing its checks, so the validation is separate context, not independent replication.

## Limits

- The design is not the paper's. This study draws labels with replacement from each system's 1,000 labeled answers, so the true rate is known, while the paper draws them without replacement from a pool of 3,000 rows, 2,000 of which carry no human label, and reports interval widths only. Coverage under this study's design is reported in `FINDINGS.md`, under "Methods and limits", next to these differences.
- The paper does not state the variance divisor, the minimum labels per stratum or whether lambda_k is clipped to [0, 1], so this study used the combination that reproduces its Figure 2 widths. The authors' implementation may differ in ways the widths do not show.
- One benchmark and one autorater: AttributedQA with its AutoAIS score, 18 systems answering the same 1,000 questions, n from 50 to 500 and K from 2 to 20. Nothing here bears on Seahorse, Galaxy, Chatbot Arena or other autoraters.
- The 18 systems were fixed by a rule before the run, but their label counts and attribution rates had been seen, so they are not an unseen test set.
- Not yet run: a rerun on a second machine, and the without-replacement variant that would test the design objection (`FINDINGS.md`, Unrun).

## Licenses and credits

- Code and documents in this package: MIT (`LICENSE`).
- Data: AttributedQA ratings from google-research-datasets/Attributed-QA, Apache License 2.0. The data is not redistributed here; the scripts download and hash-check it.
- Reference code: ppi_py (MIT) through the `ppi-python` 0.2.3 wheel. Fonts: Newsreader and Atkinson Hyperlegible Next, SIL Open Font License 1.1.
- Details: `DATA_AND_LICENSES.md` and `THIRD_PARTY_NOTICES.md`.

The paper is by its authors; this package does not copy its text or figures.
