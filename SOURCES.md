# Sources

Everything here was downloaded or read on 30 Nov 2026. Copies sit under `private/` and are never published. A hash is given for every file that was downloaded and read in full.

## The paper

| Source | Version and hash | License | Used for |
|---|---|---|---|
| Fisch, Maynez, Hofer, Dhingra, Globerson, Cohen, "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation", https://arxiv.org/abs/2406.04291v2 | arXiv v2, 3 Dec 2024, 20 pages, `private/papers/2406.04291v2.pdf`, sha256 `9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d` | CC BY 4.0 (arXiv abstract page) | The study object. Read in full: text layer of all 20 pages, 16 pages also viewed as images, Figures 1 to 3 as full-resolution rasters. |
| Same paper, arXiv v1, https://arxiv.org/abs/2406.04291v1 | 6 Jun 2024, 19 pages, `private/papers/2406.04291v1.pdf`, sha256 `4bf9a2ce1b9c9f441ea4c2bc3144c006bb43f8a7c55cc8f953f5b8b9deeaf304` | CC BY 4.0 | Version check only. The Figure 2 raster is byte-identical in v1 and v2. v2 adds Appendix C, the RMSE row of Figure 1 and the trial counts. |
| LaTeX source of v2, https://arxiv.org/e-print/2406.04291v2 | `private/papers/source-2406.04291v2.tar.gz`, sha256 `c4627e6c8f1128bd567cabe7ee6efe01aeb10c23f27f7d6e783b125fc33fd76e` | CC BY 4.0 | The included sections and their commented-out lines. One comment states the AttributedQA panel used "2000 additional unlabeled data". The source also holds earlier working figures that the paper does not show. |
| NeurIPS 2024 proceedings page, https://proceedings.neurips.cc/paper_files/paper/2024/hash/c9fcd02e6445c7dfbad6986abee53d0d-Abstract-Conference.html | snapshot from stage 2, `private/sources/neurips2024-stratppi-abstract.html` | NeurIPS proceedings terms | Venue and the proceedings title, which differs from the arXiv title. |

## Code

| Source | Version | License | Used for |
|---|---|---|---|
| ppi_py, https://github.com/aangelopoulos/ppi_py | commit `3d1f0c668444907b39bd045cb9dd38e479ce7dd6` (9 Apr 2026), cloned to `private/src-clone/ppi_py` | MIT, "Copyright (c) 2023 Anastasios Angelopoulos" (LICENSE read) | Reference code for the classical and PPI++ mean intervals that the paper compares against. Read: `ppi_py/ppi.py` through end of file, the mean paths of the other modules, `tests/test_mean.py`, README files, setup files and the galaxies evaluation notebook. Not run. |
| GLIDE, https://github.com/EmertonData/glide | commit `c90f04de0384d6b06e04f57bef2ddf3b5bfe88d8`, 12 source files plus README, pyproject and LICENSE downloaded to `private/src-clone/glide` | Apache License 2.0, "Copyright 2026 Emerton Data" (LICENSE read; the GitHub API reports "Other") | A second, independently written stratified PPI++ and stratified sampler. Read to compare the small-sample choices that the paper leaves unstated. Not run. |
| OpenPPI, https://github.com/hongfu001/OpenPPI | file list only, through the GitHub API | none (GitHub API reports no license) | Not read and not used. It lists a StratPPI simulation notebook. |

## Data

| Source | Version and hash | License | Used for |
|---|---|---|---|
| AttributedQA ratings, https://github.com/google-research-datasets/Attributed-QA (`ratings.zip`) | repository main at `01f114b203ac98e9374471d26dba5e5e07f93409`; `cache/attributed-qa/ratings.zip`, 14,472,510 bytes, sha256 `ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4` | Apache License 2.0 (repository LICENSE); the README's citation block lists CC BY 4.0 | Structure only in this stage: 23 systems with 3,610 rows each; `nli_score` on all 83,030 rows; 19 systems with 1,000 human labels, and those 19 share the same 1,000 questions; four systems have 301, 573, 606 and 709 labels. No quantity was computed from the human labels. |
| Bohnet et al., "Attributed Question Answering: Evaluation and Modeling for Attributed Large Language Models", https://arxiv.org/abs/2212.08037 | `private/papers/related/2212.08037.pdf`, 15 pages, sha256 `0b493430aaf8a448b1d17d1132ae3f2e0c0fd0655d570f0ea46c924397959502` | CC BY 4.0 (citation block in the dataset README) | System identities (Tables 1 to 3), the label protocol (majority of 5 raters on 1,000 randomly chosen questions), and the fact that AutoAIS was a system component in the two reranked systems. |
| Galaxy Zoo 2, https://data.galaxyzoo.org and https://blog.galaxyzoo.org/2013/08/19/galaxy-zoo-2-data-release/ | not downloaded | no license; the release post says the data are available "for anyone to use" with citation. The scored `galaxies.npz` that ppi_py fetches states no terms. | Held. Not needed for the chosen study. |
| Seahorse and Chatbot Arena | not downloaded in this stage | see SELECTION.md | Not reproducible: the autorater scores the paper used are not released. |

## Literature read for the gap and the novelty check

Citation search, run on 30 Nov 2026:

- Semantic Scholar Graph API, citations of arXiv:2406.04291: 35 records (`private/novelty/s2-citations-0.json`).
- OpenAlex, works citing W4399455122 (the arXiv record, 34 citing) or W4415795765 (the proceedings record, 50 citing): 79 distinct titles after merging (`private/novelty/oa-citedby-*.json`).
- arXiv API abstracts for 41 identifiers (`private/novelty/arxiv-b1.xml` to `arxiv-b6.xml`), fetched by `private/novelty/fetch_arxiv.py`.
- Exa web search for: StratPPI code releases; small-stratum coverage of stratified PPI; Adaptive Stratified Active Statistical Inference; Galaxy Zoo 2 terms; two survey-statistics references.

Papers read in full or in the sections named. All are arXiv preprints unless a venue is given. Hashes are for the copies in `private/novelty/pdfs/` or `private/papers/`.

| Work | Link | What was read | sha256 of the copy |
|---|---|---|---|
| Liu, Zou, Gui, Xue, "Human Evaluation with Automatic Scores: Separating Sampling and Estimation Gains" (v1, 28 Oct 2026) | https://arxiv.org/abs/2610.38282 | all 42 pages | `127c5250c8d5fe5fc64b24e1556cf934d9f0395e018e3cbd2abc3dbc7f6b7854` |
| Hofer, Maynez, Dhingra, Fisch, Globerson, Cohen, "Bayesian Prediction-Powered Inference" (v1) | https://arxiv.org/abs/2405.06034 | Sections 4 and 5 and the coverage tables | `26d883d3f8beda0236176c3c63bb70c56728bbdbec15e4fd8bbdfba7501470f3` |
| Kher, Oikonomou, Zampetakis, "Prediction-Augmented Trees for Reliable Statistical Inference" (v2) | https://arxiv.org/abs/2510.16937 | introduction, method summary, related work | `362220c6fffa21e92fa3ac1b22e68eebb2bab7ae47ab334945f0fb381c2e2777` |
| Angelopoulos, Eisenstein, Berant, Agarwal, Fisch, "Cost-Optimal Active AI Model Evaluation" (v1) | https://arxiv.org/abs/2506.07949 | Section 4 (policy transfer and burn-in) and Appendix B.6 | `2e030aa5b5bb7cbd02ac9032bc20272bbd90825a98281c02c8b900a3400305ab` |
| Fisch et al., "CollabEval" (v1) | https://arxiv.org/abs/2607.05046 | Sections 5 and 6, Appendix B (AQA protocol) | `09e138e0442a32dd1e2089b9dea5c25edf2f56fe350465c01d3739fb5b80e8c5` |
| Merad, Martinon, Raki, "Industrializing Prediction-Powered Inference: The GLIDE Library" (v3) | https://arxiv.org/abs/2605.31278 | Section 6 (validation case study) | `c907629e4c3720cf630591fef62a58ffb48fbb46dabddd5e6a55d557ecb44d2c` |
| Choi et al., "From Self-Confidence to Statistical Accuracy" (v1) | https://arxiv.org/abs/2610.35698 | Section 3 (stratified estimator and its finite-sample bound) | `09082d5250c2d65e0fd96ef0f97475b1c7c22b81dba741fda112cfb982827eb3` |
| Emmenegger, Stahler, Podimata, "Prediction-Powered Inference Across Many Tasks" (v1) | https://arxiv.org/abs/2605.29249 | abstract and first page | `9fe0383cc3980319cec959866c6d3069880414201b82507bfe14522b7256b207` |
| Tan, Zrnic, "Valid Inference with Synthetic Data via Task Exchangeability" (v2) | https://arxiv.org/abs/2606.13629 | abstract and introduction | `3702aa8f53cc334edbf9729d92bad636266282ef945eeaa1b504df8c0c9710e0` |
| Dobriban, "Statistical Methods in Generative AI" | https://arxiv.org/abs/2509.07054 | the passage that cites the paper | `eb867a40c27e46277fa78083faf91b9e80e4363cdb514ab07a292531c98e8d02` |
| Cowen-Breen et al., "Multiple-Prediction-Powered Inference", ICLR 2026 | https://arxiv.org/abs/2603.27414 | abstract (full copy from stage 2) | `7ecbcb7cfeb7d439a41525c906cdca0ab3cebda0395e062857e3ef08d23bab2e` |

Read as abstracts only, from the arXiv API or the publisher page:

- Mani, Xu, Lipton, Oberst, "No Free Lunch: Non-Asymptotic Analysis of Prediction-Powered Inference", https://arxiv.org/abs/2505.20178 (also its Proposition 4.6, from the HTML version).
- Eyre, Madras, "Regression for the Mean: Auto-Evaluation and Inference with Few Labels through Post-hoc Regression", ICML 2025, https://arxiv.org/abs/2411.12665
- Mohanty, Khanna, "Adaptive Stratified Active Statistical Inference", https://www.alphaxiv.org/abs/2607.adaptive-stratified-active-statistical-inference (alphaXiv page; no arXiv identifier found).
- Arawjo, "How to Run Statistics over LLM Judges and Trust the Results", https://arxiv.org/abs/2609.35815
- Li, Zrnic, Candes, "Robust Sampling for Active Statistical Inference", NeurIPS 2025, https://arxiv.org/abs/2511.08991
- Kluger, Bates, "M-estimation under Two-Phase Multiwave Sampling with Applications to Prediction-Powered Inference", https://arxiv.org/abs/2602.16933
- Kluger, Lu, Zrnic, Wang, Bates, "Prediction-Powered Inference with Imputed Covariates and Nonuniform Sampling", https://arxiv.org/abs/2501.18577
- Mozer, Pashley, Miratrix, "Stratified Sampling for Model-Assisted Estimation with Surrogate Outcomes", https://arxiv.org/abs/2602.12992
- Yamin, "When and How to Pilot: Design Rules for Two-Wave Experiments", https://arxiv.org/abs/2607.16982
- van der Laan, van der Laan, "Calibeating Prediction-Powered Inference", https://arxiv.org/abs/2604.21260
- Shen, Balashankar, Fisch, Madras, Rodrigues, "Robust LLM Evaluation with Boundedly Bad Judges", https://arxiv.org/abs/2604.03257
- Kawano, Li, Parker, "Prediction-Powered Smoothing and Validation for Disaggregated AI Evaluation", https://arxiv.org/abs/2609.20758
- Fogliato, Patil, Monfort, Perona, "A Framework for Efficient Model Evaluation through Stratification, Sampling, and Estimation", ECCV 2024, https://arxiv.org/abs/2406.07320
- Dorner, Nastl, Hardt, "Limits to scalable evaluation at the frontier: LLM as Judge won't beat twice the data", ICLR 2025, https://arxiv.org/abs/2410.13341
- Lee, Kim, "Statistical Optimality of Prediction-Powered Inference", https://arxiv.org/abs/2606.08730, and "MEC: Machine-Learning-Assisted Generalized Entropy Calibration", https://arxiv.org/abs/2604.05446
- Cortinovis, Caron, "FAB-PPI", ICML 2025, https://arxiv.org/abs/2502.02363
- Xu, Sun, "Filtered Prediction-Powered Inference", https://arxiv.org/abs/2602.10464
- Vadlamani et al., "Transfer Calibrated Prediction Powered Inference", https://arxiv.org/abs/2609.34156
- Broska, Howes, "Cluster-Robust Prediction-Powered Inference", https://arxiv.org/abs/2610.09601
- Song, Kluger, Parikh, Gu, "Demystifying Prediction Powered Inference", https://arxiv.org/abs/2601.20819
- Salerno et al., "Do We Really Even Need Data?", https://arxiv.org/abs/2512.05456
- Marsigli, Lopez de Haro, "Label-Efficient Monitoring of Classification Models via Stratified Importance Sampling", https://arxiv.org/abs/2601.22326
- Li, Mukherjee, Pal, "LLM Judge Validation Under Sparse Overlap", https://arxiv.org/abs/2609.31857
- Cheng et al., "Cost-Efficient LLM Evaluation", https://arxiv.org/abs/2609.29140
- Sfyraki, Wang, "Revisiting Active Sequential Prediction-Powered Mean Estimation", https://arxiv.org/abs/2604.18569
- Ashouritaklimi et al., "Prediction-Powered Active Testing", https://arxiv.org/abs/2607.08347
- Brawand et al., "Active Multiple-Prediction-Powered Inference", https://arxiv.org/abs/2605.08429
- Koomullil, "Counting Under Disagreement", https://arxiv.org/abs/2611.13215
- Shirota, "Conditional validity of prediction-powered inference for spatially dependent finite populations", https://arxiv.org/abs/2608.10356
- Feng et al., "Noisy but Valid", https://arxiv.org/abs/2601.20913
- Franco, Little, Louis, Slud, "Comparative Study of Confidence Intervals for Proportions in Complex Sample Surveys", Journal of Survey Statistics and Methodology 7(3):334-364, 2019, https://doi.org/10.1093/jssam/smy019 (abstract and results summary from PMC6690503)
- Korn, Graubard, "Confidence intervals for proportions with small expected number of positive counts estimated from survey data", Survey Methodology 24:193-201, 1998, https://www150.statcan.gc.ca/n1/en/catalogue/12-001-X19980024356 (abstract)

## What was not used

- No model was run and no package was installed in this stage.
- The ppi_py and GLIDE code was read, not executed.
- The AttributedQA human labels were not aggregated in this stage. The per-system attribution rates that appear in GAP.md come from published tables (Bohnet et al. Table 2; Liu et al. Section G.1), not from the file.
