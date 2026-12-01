# Paper selection: William W. Cohen, Carnegie Mellon University

Checked 30 Nov 2026. Candidates come from his own publication list (https://wwcohen.github.io/pubs-s.html and https://wwcohen.github.io/pubs.html, both last modified 26 Nov 2026), arXiv metadata, and each paper's author block. The window is 2023 onward. No paper was pre-assigned, so all twelve candidates went through the same gate.

Chosen paper: "Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation" (Fisch, Maynez, Hofer, Dhingra, Globerson and Cohen, NeurIPS 2024). The reasons are under "Why the winner won".

Nothing was run to make this selection. Every compute figure below is an estimate and is unrun.

## How candidates were judged

The feasibility gate is hard. All six checks must pass.

- Authorship: the paper is on his own publication list and his name is in the author block, with a matching affiliation or co-author record. A name match alone does not count.
- Access: the full text is open.
- Artifact: released code under a license, or a method the paper specifies well enough to reimplement. Code without a license may be read privately but is never copied.
- Data: public and licensed, including any model outputs the method consumes.
- Compute fit: CPU-only Apple laptop, free tools, no paid API, about 4 hours for the primary run.
- Scale: the paper's effect should still show at the scale this machine can run.

Substance is scored for every candidate so the trade-offs are visible, but only gate survivors are ranked. The weights are scientific value 30, centrality to his current work 25, extension headroom 20, scale invariance 15, and application and fit with Harsh's background 10. The scores are judgments made on 30 Nov 2026 from the papers and his publication list.

## Gate summary

| # | Paper (short) | Venue | Cohen's position | Gate | Substance |
|---|---|---|---|---|---|
| 1 | Stratified PPI for hybrid LM evaluation | NeurIPS 2024 | 6 of 6 | pass | 88 |
| 2 | CollabEval | arXiv 2026 | 6 of 8 | pass on a subset of data | 83 |
| 3 | Bayesian PPI | arXiv 2024 | 6 of 6 | pass | 75 |
| 4 | SEMQA | NAACL 2024 | 6 of 7 | conditional, smallest models only | 51 |
| 5 | Coding LLMs learn interpretable models | arXiv 2026 | 3 of 3 | fail: compute | 85 |
| 6 | Multiple-PPI | ICLR 2026 | 4 of 7 | fail: data, compute | 74 |
| 7 | Localizing errors for LLM planners | arXiv 2026 | 2 of 2 | fail: paid API, scale | 73 |
| 8 | Semi-structured reasoners audited | arXiv 2025 | 5 of 5 | fail: compute | 72 |
| 9 | Watch Your Steps (program trace prompting) | arXiv 2024 | 2 of 2 | fail: paid API, scale | 71 |
| 10 | Reusable agent subroutines | arXiv 2026 | 4 of 4 | fail: paid API | 68 |
| 11 | Pandora's AI Model Routing Box | NeurIPS 2026 | 4 of 8 | fail: data, compute | 67 |
| 12 | CrossWordBench | COLM 2025 | 5 of 7 | fail: data, scale | 54 |

## 1. Stratified Prediction-Powered Inference for Hybrid Language Model Evaluation

- Venue and version: NeurIPS 2024. The proceedings title is "Stratified Prediction-Powered Inference for Effective Hybrid Evaluation of Language Models" (https://proceedings.neurips.cc/paper_files/paper/2024/hash/c9fcd02e6445c7dfbad6986abee53d0d-Abstract-Conference.html, first page 111489). Version read: arXiv 2406.04291v2, 3 Dec 2024, 20 pages.
- Authors: Adam Fisch, Joshua Maynez, R. Alex Hofer, Bhuwan Dhingra, Amir Globerson, William W. Cohen. Cohen is 6 of 6.
- Authorship evidence: listed on his page as NeurIPS-2024; the proceedings metadata lists "Cohen, William W."; the paper gives his affiliation as Google DeepMind, and his home page says he worked full-time at Google until March 2024; co-author Bhuwan Dhingra is on his page as a former PhD student.
- Open access: https://arxiv.org/abs/2406.04291
- Code: no official release. The paper gives pseudocode (Algorithm 1) and closed forms for the per-stratum weights (Proposition 2) and the label allocation (Proposition 3, Example 2, Appendix B). The classical and PPI++ baselines exist in ppi_py (https://github.com/aangelopoulos/ppi_py), MIT License (LICENSE read: "Copyright (c) 2023 Anastasios Angelopoulos"), main branch at commit 3d1f0c668444907b39bd045cb9dd38e479ce7dd6 (10 Apr 2026). ppi_py does not implement the stratified method. A third-party repository that lists the method (hongfu001/OpenPPI) has no license file and is not used.
- AttributedQA data: https://github.com/google-research-datasets/Attributed-QA (file ratings.zip). The repository LICENSE is Apache License 2.0 (read); the README names no separate data license. Contents checked on 30 Nov 2026: 83,030 rows (23 systems by 3,610 questions), an autorater entailment score (nli_score) on every row, and a human Y or N label on 21,189 rows. Nineteen systems have 1,000 human labels each and four have 301, 573, 606 and 709. The README's figure of 23,000 human labels is higher than what the file holds.
- Seahorse data: the labels are CC BY 4.0 (README statement; the repository has no LICENSE file). The autorater scores the paper used (outputs of an mT5-XXL metric) are not in the release. The released metric models (google/seahorse-xxl-q4 and google/seahorse-large-q4 on Hugging Face, CC BY 4.0) ship only as pytorch_model.bin pickle files, which this project's isolation rule does not allow, and the XXL model has 13B parameters. The Seahorse panel cannot be reproduced here.
- Galaxy data: ppi_py downloads it as a .npz file from Google Drive. No license is stated on that file or on data.galaxyzoo.org (checked 30 Nov 2026). Held until a license is found and kept out of public claims.
- Chatbot Arena data (Appendix C, Figure 3): the battles dataset is Apache-2.0 on Hugging Face (lmarena-ai/arena-human-preference-55k, moved from lmsys/lmsys-arena-human-preference-55k). The judge scores came from Gemini Ultra and are not released, so this panel is not reproducible as published.
- Gate: authorship pass; access pass; artifact pass (reimplementation from the paper, MIT library for the baselines); data pass (AttributedQA, with the other three panels excluded or held as above); compute pass (no model inference; each trial computes means, variances and covariances over at most 3,610 rows, and the paper's protocol uses 1,000 trials per labeled-sample size; estimated at minutes on CPU, unrun); scale pass (the method consumes released autorater scores, so this machine runs the AttributedQA panel at the paper's own scale).
- Result: PASS. Reproduction mode R2, an independent reimplementation run on released scores.
- Substance, 88 of 100:
  - Scientific value 24 of 30. The paper asks when stratifying on the autorater's own score narrows the confidence interval for a model's accuracy. That answer matters to anyone paying for human labels. The released file has 23 systems while the paper reports one, so generality across systems can be measured.
  - Centrality 23 of 25. He is the last author, and his list shows the line continuing through 2026: Bayesian PPI (2024), Multiple-PPI (ICLR 2026), CollabEval (2026) and a routing paper at NeurIPS 2026.
  - Headroom 18 of 20. The paper states its open points. It leaves "the study of such post-stratified estimators to future work" for labels collected without stratification. It reports that uncalibrated LLM-judge confidence makes the allocation heuristic "overly aggressive at higher n". The number of strata is fixed in advance.
  - Scale invariance 15 of 15. No model is trained or run, so laptop scale equals paper scale for this panel.
  - Application and fit 8 of 10. The natural application is a labeling-budget planner (how many human labels to buy in each autorater-score stratum, and the interval width that budget buys), which is close to the AI-tooling work in Harsh's background.

## 2. CollabEval: Statistically Efficient Collaborative Model Evaluation via Matrix Completion

- Venue and version: arXiv 2607.05046v1, 6 Jul 2026, 33 pages. His list marks it "in progress".
- Authors: Adam Fisch, Daniel Deutsch, Joshua Maynez, Alekh Agarwal, Jonathan Berant, William Cohen, Amir Globerson, Jacob Eisenstein. Cohen is 6 of 8.
- Authorship evidence: on his list; Google DeepMind and Google Research in the author block; Fisch, Maynez and Globerson are also authors of the chosen paper.
- Open access: https://arxiv.org/abs/2607.05046
- Code: none found in the paper.
- Data: AlpacaEval 2.0 (https://github.com/tatsu-lab/alpaca_eval, Apache License 2.0, LICENSE read; its submissions are outputs of many commercial and open models), MMLU, AttributedQA (Apache-2.0, as above), WMT24++, and SWE-bench item-level leaderboard results (the SWE-bench experiments repository had no LICENSE file on its main branch on 30 Nov 2026). The MMLU and WMT24++ score sources were not checked.
- Gate: authorship pass; access pass; artifact pass with risk (low-rank completion plus cross-prediction PPI, where the completion method, rank and folds leave more choices open than in the chosen paper); data pass for AttributedQA and AlpacaEval only; compute pass (matrix completion on score matrices with tens to a few hundred models, for example 23 systems by 3,610 questions for AttributedQA and 221 AlpacaEval submissions; estimated at minutes, unrun); scale pass.
- Result: PASS on a subset of its five datasets.
- Substance, 83: scientific value 24 (reusing past evaluation runs as control variates is cheap and general); centrality 24 (his group's newest PPI work); headroom 13 (new and unrefereed, with few stated limits; the obvious extension is how many anchor models are needed); scale invariance 15; application and fit 7.

## 3. Bayesian Prediction-Powered Inference

- Venue and version: arXiv 2405.06034v1, 9 May 2024, 19 pages. His list marks it "in progress".
- Authors: R. Alex Hofer, Joshua Maynez, Bhuwan Dhingra, Adam Fisch, Amir Globerson, William W. Cohen. Cohen is 6 of 6.
- Authorship evidence: on his list; the same six authors wrote the chosen paper, which cites this one as concurrent work. The PDF's text layer does not include the affiliation legend.
- Open access: https://arxiv.org/abs/2405.06034
- Code: none found.
- Data: Seahorse and AttributedQA, the same sources as the chosen paper, with the same Seahorse problem.
- Method: Beta and Dirichlet posteriors with Monte Carlo integration, which runs on a CPU.
- Gate: all six checks pass for the AttributedQA panel. Result: PASS.
- Substance, 75: scientific value 19 (credible intervals rather than frequentist coverage, and never refereed); centrality 21; headroom 13 (its stratified estimates overlap with the chosen paper, which discusses them as concurrent work but leaves them out of its experiments); scale invariance 15; application and fit 7. It is more useful later as a comparison method than as the main study.

## 4. SEMQA: Semi-Extractive Multi-Source Question Answering

- Venue and version: NAACL 2024; arXiv 2311.04886v2, 30 Jun 2024, 19 pages.
- Authors: Tal Schuster, Adam D. Lelkes, Haitian Sun, Jai Gupta, Jonathan Berant, William W. Cohen, Donald Metzler. Cohen is 6 of 7.
- Authorship evidence: on his list; Google DeepMind and Google Research in the author block; Haitian Sun is on his page as a former PhD student.
- Open access: https://arxiv.org/abs/2311.04886
- Code and data: https://github.com/google-research-datasets/QuoteSum, CC BY-SA 4.0 (LICENSE read). QuoteSum has 4,009 semi-extractive answers to 1,376 questions.
- Models: fine-tuned T5 and Flan-T5 from small to XXL, and few-shot PaLM 2, which is closed.
- Gate: authorship, access, artifact and data pass; compute passes only for fine-tuning Flan-T5 small or base on CPU (estimated at hours, unrun); scale is partial, because the few-shot PaLM 2 rows and the large fine-tuned rows are out of reach.
- Result: conditional pass, reduced scale (R4) only.
- Substance, 51: scientific value 15; centrality 10 (a 2023 Google project where he is 6 of 7, outside his current line); headroom 12; scale invariance 8; application and fit 6.

## 5. Coding LLMs Can Be Harnessed to Learn Interpretable Models from Data

- Venue and version: arXiv 2610.14006v1, 28 Sep 2026, 43 pages. His list marks it "in progress".
- Authors: Aditya Kumar, Cassandra A. Cohen, William W. Cohen. Cohen is 3 of 3.
- Authorship evidence: on his list; Carnegie Mellon University in the author block; Aditya Kumar is on his page as a current PhD student.
- Open access: https://arxiv.org/abs/2610.14006
- Code: https://github.com/Sylindril/CLIPPER has no LICENSE file (GitHub reports no license and the raw LICENSE path returns 404). Private reading only.
- Data: tabular and text classification datasets; licenses not checked.
- Models: the default coding model is Gemini 3.1 Flash-Lite, a paid API. The model comparison table reports six models within 1.5 points of each other, including the open-weight Qwen 3.5 9B.
- Gate: authorship and access pass; artifact conditional (reimplementation needed); data not checked; compute fail (one LLM call per learned rule, across boosting rounds, datasets and ten seeds; a 9B model on CPU alone would need far more than 4 hours for a meaningful subset; estimate, unrun); scale is the best of the LLM candidates (the Qwen 3.5 9B row), though 9B is above the plan's limit of about 8B parameters.
- Result: FAIL on compute.
- Substance, 85: scientific value 24; centrality 25 (his newest work, last author, with his student); headroom 17; scale invariance 11; application and fit 8. This is the strongest candidate for a machine with a GPU or a local model server.

## 6. Multiple-Prediction-Powered Inference

- Venue and version: ICLR 2026. Read as arXiv 2603.27414v1, 28 Mar 2026, 45 pages. His list links OpenReview id gJZ5rf2bS4; the OpenReview PDF refused a scripted download (HTTP 403), so the arXiv copy was read.
- Authors: Charlie Cowen-Breen, Alekh Agarwal, Stephen Bates, William W. Cohen, Jacob Eisenstein, Amir Globerson, Adam Fisch. Cohen is 4 of 7.
- Authorship evidence: on his list as ICLR 2026; Google DeepMind and Google Research in the author block.
- Open access: https://arxiv.org/abs/2603.27414
- Code: none found.
- Data: Chatbot Arena win-rates with Gemini 2.5 Pro and Gemini 2.5 Flash as autoraters, ProcessBench with Gemini 2.5 Pro at several thinking budgets, and a biography factuality task. The autorater outputs are not released, and the costs come from the Gemini API price list.
- Gate: authorship, access and artifact pass; data fail (autorater outputs unreleased); compute fail (a paid API, or local models whose cost and correlation structure differ from the one the paper studies); scale fail for the same reason.
- Result: FAIL.
- Substance, 74: scientific value 24; centrality 22; headroom 15; scale invariance 5; application and fit 8.

## 7. Localizing and Correcting Errors for LLM-based Planners

- Venue and version: arXiv 2602.00276v3, 6 Sep 2026, 32 pages. His list marks it "in progress".
- Authors: Aditya Kumar, William W. Cohen. Cohen is 2 of 2.
- Authorship evidence: on his list; Carnegie Mellon University in the author block; the first author is his current PhD student.
- Open access: https://arxiv.org/abs/2602.00276
- Code: the paper describes a code appendix and problem generators; no public repository was found. It uses the Tarski planning library (license not checked).
- Data: generated gridworld, maze, Sokoban and BlocksWorld problems.
- Models: DeepSeek V3 and V3.1 through the DeepSeek API, and Claude Haiku 4.5 and Claude Sonnet 4.5 through the Anthropic API.
- Gate: compute fail (paid APIs); scale fail (the claims are about these API models, and an 8B local planner would test a different claim).
- Result: FAIL.
- Substance, 73: scientific value 22; centrality 24; headroom 15; scale invariance 4; application and fit 8.

## 8. Semi-structured LLM Reasoners Can Be Rigorously Audited

- Venue and version: arXiv 2505.24217v2, 29 Sep 2025, 20 pages. His list marks it "in preparation".
- Authors: Jixuan Leng, Cassandra A. Cohen, Zhixian Zhang, Chenyan Xiong, William W. Cohen. Cohen is 5 of 5.
- Authorship evidence: on his list; Carnegie Mellon University in the author block; the first author is his current PhD student.
- Open access: https://arxiv.org/abs/2505.24217
- Code: no link in the v2 text. The doctest-prompting repository (https://github.com/wwcohen/doctest-prompting) has audit and training folders that look related, but it has no LICENSE file.
- Data: BIG-Bench Hard (MIT, LICENSE read), GSM8K, MATH500 and MedCalcBench (not checked), plus supervised fine-tuning traces generated with Claude Sonnet 3.5 and 3.7.
- Compute, from the paper: "All models are trained using verl (Sheng et al., 2024) on 8 H100 GPUs, with evaluations conducted on 1 H100."
- Gate: compute fail; scale fail.
- Result: FAIL.
- Substance, 72: scientific value 23; centrality 24; headroom 15; scale invariance 3; application and fit 7.

## 9. Watch Your Steps: Observable and Modular Chains of Thought

- Venue and version: arXiv 2409.15359v2, 1 Oct 2024, 19 pages. His list marks it "in preparation".
- Authors: Cassandra A. Cohen, William W. Cohen. Cohen is 2 of 2.
- Authorship evidence: on his list; Carnegie Mellon University in the author block.
- Open access: https://arxiv.org/abs/2409.15359
- Code and prompts: https://github.com/wwcohen/doctest-prompting has no LICENSE file (GitHub reports none and the raw LICENSE path returns 404). Private reading only.
- Data: BIG-Bench Hard, MIT (LICENSE read).
- Models: the prompts were developed and run on Anthropic's Sonnet 3, a paid API. Table 3 (dev set, six-task subset, model names as printed) shows program trace prompting below chain of thought on small open models: Llama-3.1 7B 64.5 against 77.8, Gemma2 9B 69.3 against 82.2, Gemma2 2B 31.0 against 43.8. The open model near parity, Deepseek Coder-v2 (89.2 against 92.0), is released only in sizes above the plan's limit of about 8B parameters.
- Gate: artifact conditional (the prompts would have to be rewritten); compute fail (paid API for the headline); scale fail (Table 3).
- Result: FAIL.
- Substance, 71: scientific value 22; centrality 22; headroom 15; scale invariance 4; application and fit 8.

## 10. Learning Reusable Agent Subroutines from Experience

- Venue and version: arXiv 2606.02994v2, 14 Oct 2026, 28 pages; v2 renames the method ARISE. His list uses this link for two titles, this one and "Learning to Construct Practical Agentic Systems".
- Authors: Zhihan Lei, Jiarui Yan, Joshua Momo, William W. Cohen. Cohen is 4 of 4.
- Authorship evidence: on his list; Carnegie Mellon University in the author block.
- Open access: https://arxiv.org/abs/2606.02994
- Code: none found.
- Models: DeepSeek-V3 and Gemini 2.5 Flash. The paper reports API cost per task in dollars, for example $3.63 and $13.14.
- Gate: compute fail (paid APIs); scale fail.
- Result: FAIL.
- Substance, 68: scientific value 20; centrality 22; headroom 14; scale invariance 4; application and fit 8.

## 11. Pandora's AI Model Routing Box: Efficient Allocation with Costly Value Estimation

- Venue and version: NeurIPS 2026 on his list; read as arXiv 2608.20316v2, 21 Aug 2026, 28 pages.
- Authors: Adam Fisch, Shubhendu Trivedi, Fantine Huot, William W. Cohen, Michael Kaisers, Mirella Lapata, Kate Larson, Jacob Eisenstein. Cohen is 4 of 8.
- Authorship evidence: on his list; Google DeepMind in the author block.
- Open access: https://arxiv.org/abs/2608.20316
- Code: none found.
- Data and compute: the value estimators were trained "running on 64 Google TPUs", and the retrieval domain used about 500k Gemini 2.5 Flash-Lite calls and about 500k Gemini 2.5 Flash calls. The routing policy itself "was run on CPU at minimal cost", but its inputs are not released. One domain uses the EmbedLLM benchmark (license not checked).
- Gate: data fail; compute fail.
- Result: FAIL.
- Substance, 67: scientific value 22; centrality 20; headroom 14; scale invariance 5; application and fit 6.

## 12. CrossWordBench: Evaluating the Reasoning Capabilities of LLMs and LVLMs with Controllable Puzzle Generation

- Venue and version: COLM 2025; arXiv 2504.00043v2, 11 Aug 2025, 27 pages.
- Authors: Jixuan Leng, Chengsong Huang, Langlin Huang, Bill Yuchen Lin, William W. Cohen, Haohan Wang, Jiaxin Huang. Cohen is 5 of 7.
- Authorship evidence: on his list; CMU in the author block; the first author is his current PhD student.
- Open access: https://arxiv.org/abs/2504.00043
- Code: https://github.com/SeanLeng1/CrossWordBench, GPL-3.0 (LICENSE read).
- Data: https://huggingface.co/datasets/HINT-lab/CrossWordBench is gated (it needs a signed-in account) and its card states no license. Puzzles can be regenerated with the GPL code from word and clue pairs taken from public online repositories and from WordNet definitions; the terms of those word lists were not checked.
- Models: more than 20, from 3B open-weight models to proprietary reasoning models. The headline result is that reasoning models such as o3-mini and DeepSeek-R1 beat non-reasoning ones.
- Gate: data fail (gated, no license); scale fail.
- Result: FAIL.
- Substance, 54: scientific value 17; centrality 12; headroom 13; scale invariance 5; application and fit 7.

## Papers from 2023 onward that were not candidates

- MEMORY-VQ (NAACL 2024), GLIMMER (2023), "Pre-computed memory or on-the-fly encoding?" (2023), FiDO (ACL 2023 Findings), "Beyond Contrastive Learning" (ACL 2023), "Scenario-based Question Answering with Interacting Contextual Properties" (ICLR 2023), "Answering Ambiguous Questions with a Database of Questions, Answers, and Revisions" (2023), "Characterizing Tradeoffs in Language Model Decoding with Informational Interpretations" (2023), WinoDict (EACL 2023) and "QA Is the New KR" (AAAI 2023): not assessed for feasibility. The twelve slots went to his 2024 to 2026 work, which the plan weights for centrality, so no feasibility claim is made about these.
- Re-Imagen (ICLR 2023), subject-driven text-to-image generation (NeurIPS 2023), Instruct-Imagen (CVPR) and MuRAG (listed under 2023 on his page): judged from the titles only. These are image generation or multimodal retrieval models, which need far more compute than this machine has.
- The two VLM agent papers from 2024 (NeurIPS 2024 and an RLC 2024 workshop): not assessed in depth.
- "Decentralized LLM Workflows via Sequential Auctions" (arXiv 2026): not assessed in depth. Its abstract describes markets of LLM agents with learned bidders, including PPO.
- "Program of Thoughts Prompting" and "Attributed Question Answering" are listed under 2022, outside the window. The second is the source of the chosen paper's AttributedQA data.

## Why the winner won

- Three candidates pass the gate on released data without running any model: this paper, CollabEval and Bayesian PPI. This paper is the only refereed one of the three (NeurIPS 2024), and its AttributedQA panel needs one released file that carries both human labels and autorater scores under Apache-2.0.
- He is the last author, and his group's PPI work continues after it with Multiple-PPI (ICLR 2026) and CollabEval (2026).
- The paper names its own open problems, and the post-stratification one can be tested on the same released file, across 23 systems instead of 1.
- CollabEval (83) leaves its matrix-completion choices open; of its five score sources, one has no license file and two were not checked. The chosen paper's AttributedQA panel is one fully specified computation.
- Bayesian PPI (75) overlaps with the chosen paper and reports credible intervals rather than frequentist coverage, so it fits better as a comparison method.
- The interpretable-models paper (85) scores higher on centrality but failed the gate: it needs an LLM call per learned rule and cannot run at a meaningful scale on a CPU alone in about 4 hours.

## Problems found and how they are handled

1. No official code. The reproduction is R2: reimplement Algorithm 1 and Propositions 2 and 3, and take the classical and PPI++ baselines from ppi_py (MIT) or reimplement them.
2. The Seahorse panel is not reproducible here: the scores are unreleased, the metric weights are pickle-only, and the XXL metric has 13B parameters.
3. The Galaxy panel is held until its license is found.
4. The Chatbot Arena appendix used a Gemini Ultra judge, which is not available. A local judge would be a new experiment rather than a reproduction, and the conversations are user data, so the ethics gate in plan section 5.6 would apply.
5. Two AttributedQA details for the read stage: which system the paper means by its highest-scoring retrieve-and-read system, and how the paper's "1000 human labels and 3000 autorater labels" maps onto 3,610 rows per system.
6. The Figure 1 caption says 5k trials, while Section 5.1 says results are averaged over 1k trials.
7. The arXiv v2 title differs from the NeurIPS proceedings title.

The arXiv v2 PDF read for this selection has sha256 9fab73121e60b8c2635a123c82189f52c7f3d4b5f282dc457c2939ad84e4955d.
