# Assignment 1 – Detecting Scientific Conflicts with Prompting

Ruchika Bhamre · Matriculation no. 434183 · Repository: https://github.com/ruchikabhamre/scientific-conflict-detection

## 1. Paper pairs and how I found them

I looked for well-known re-evaluations, replications and follow-up studies, starting from replication studies and papers that directly name an earlier result in their title. I chose pairs from three fields and with three different kinds of disagreement. All six papers are openly available as PDFs.

| Pair | Paper A | Paper B | Why it is a real disagreement | Type |
|---|---|---|---|---|
| 1 | He et al. 2017, *Neural Collaborative Filtering* (WWW) | Rendle et al. 2020, *NCF vs. Matrix Factorization Revisited* | Same datasets (MovieLens 1M, Pinterest), metrics (HR@10, NDCG@10) and protocol. Paper A says NeuMF beats MF (Sec. 4.2, Fig. 4). Paper B tunes the MF baseline properly and MF wins (Sec. 3.3, Fig. 2, Table 1: HR@10 0.7294 vs 0.7093 on MovieLens). | methodological_disagreement |
| 2 | Bem 2011, *Feeling the Future* (JPSP) | Ritchie, Wiseman & French 2012, *Failing the Future* (PLoS ONE) | Paper A, Exp. 9: retroactive facilitation of recall, d = 0.42, p = .002. Paper B ran three pre-registered exact replications (n = 150, combined p = .83). | replication_failure |
| 3 | Kahneman & Deaton 2010 (PNAS) | Killingsworth 2021 (PNAS) | Paper A: emotional well-being plateaus at about $75k/year. Paper B: experienced well-being rises linearly with log(income), with the same slope above $80k. Paper B links the difference to the binary (yes/no) measure in Paper A. | contradictory_results |

## 2. Method and prompts

Each prompt contains the two abstracts, labelled `<paper_a>` and `<paper_b>`, and the six conflict categories from the assignment. The model must return JSON with `conflicting_claim`, `conflict_type` and `explanation`. The paper texts are identical across strategies (`inputs/`), so only the prompt changes. Model: **Qwen 2.5 7B Instruct** (`qwen2.5:7b`), a free open model run locally with Ollama (temperature 0, seed 42), so no API key is needed and the run can be reproduced.

- **S1 zero-shot:** direct instruction plus category list. Return JSON only.
- **S2 few-shot:** S1 plus two worked examples with invented papers (an effect-size case and a scope-mismatch case), so that the examples do not reveal the answers for my pairs.
- **S3 structured comparison:** the model first writes out, for each paper, the question, data, method and finding. It then compares them, decides on the cause of the disagreement, and gives the JSON in a code block.

The full prompt texts are in `prompts/`, and every output file stores the exact prompt that was sent.

## 3. Results

Type correct = automatic check against the gold label ("partial" = an alternative type I accept in the gold file). Claim correct and Explanation (1–5) = my manual judgement.

| Pair | Strategy | Gold type | Predicted type | Type correct | Claim correct | Expl. (1–5) |
|---|---|---|---|---|---|---|
| 1 | S1 zero-shot | methodological_disagreement | contradictory_results | no | partial | 3 |
| 1 | S2 few-shot | methodological_disagreement | methodological_disagreement | yes | yes | 4 |
| 1 | S3 structured | methodological_disagreement | contradictory_results | no | partial | 2 |
| 2 | S1 zero-shot | replication_failure | replication_failure | yes | yes | 4 |
| 2 | S2 few-shot | replication_failure | replication_failure | yes | partial | 3 |
| 2 | S3 structured | replication_failure | replication_failure | yes | yes | 4 |
| 3 | S1 zero-shot | contradictory_results | contradictory_results | yes | partial | 3 |
| 3 | S2 few-shot | contradictory_results | contradictory_results | yes | partial | 3 |
| 3 | S3 structured | contradictory_results | methodological_disagreement | partial | yes | 2 |

| Strategy | Type correct (of 3) | Mean explanation score |
|---|---|---|
| S1 zero-shot | 2 | 3.3 |
| S2 few-shot | 3 | 3.3 |
| S3 structured | 1 (+1 partial) | 2.7 |

Few-shot worked best. It was the only strategy that labelled all three types correctly, and the only one that named hyperparameter tuning as the cause in pair 1. The worked examples show that a disagreement can come from *how* a study was run, not only from opposite results. Pair 2 was easy for every strategy, because Paper B's abstract literally says "attempts to exactly replicate". Surprisingly, the structured comparison was the weakest: the extra reasoning did not add information, and the small model sometimes filled the gaps with guesses.

## 4. Failure case

**Pair 1, structured comparison (`outputs/ollama/pair1__structured_comparison.json`).** The model predicted `contradictory_results` instead of `methodological_disagreement`. Its own Step 1 notes that Paper B's data is "not explicitly stated, but likely similar to Paper A". In Step 3 it even writes that the papers "are not testing the same hypothesis with the same methods", but it still chooses `contradictory_results`. Its claim ("the effectiveness of using an MLP ... compared to the dot product") is too vague to state what is disputed.

Likely causes:
1. **Missing evidence.** Neither abstract says that Paper B used the same datasets, metrics and protocol, or how the baseline was tuned. So the model cannot see that the only real difference is the tuning of the MF baseline.
2. **Overlapping categories.** "Opposite findings" is the most obvious surface feature, and `contradictory_results` describes it. A small 7B model falls back to that label even when its own analysis points elsewhere: the reasoning and the final answer are not consistent.

The zero-shot prompt made the same type error. Only the few-shot prompt, whose example shows that a weaker control can explain a difference, led the model to the correct type.

**Second, related failure: pair 3, structured comparison.** The claim was exactly right ("Paper A reports a plateau at $75,000, Paper B finds none"), but the explanation blames the "smaller" dataset. The real reason given by Paper B is that Paper A used yes/no questions, so most answers were already at the ceiling, whereas Paper B used a continuous scale. That reason does not appear in either abstract, so the model invented a plausible one.

## 5. Can a conflict be identified from abstracts alone?

Partly. The abstracts are enough to see *that* the papers disagree and roughly *on what*. Paper B in pairs 2 and 3 even names the earlier finding it contradicts. But the abstracts usually lack the evidence needed to explain *why*, and therefore to choose between the overlapping categories:

- **Pair 1:** Paper A's abstract names neither the baselines nor the datasets. Paper B's abstract gives no numbers and does not say it used the same benchmark. The baseline tuning details (Rendle Sec. 3.2) and the result tables are missing.
- **Pair 2:** Bem's abstract summarises all nine experiments (d = 0.22 overall). It does not mention Experiment 9 or its effect size, which is the one Paper B replicated. The model cannot check whether the replication matched the procedure or had enough power.
- **Pair 3:** neither abstract mentions the measurement difference (yes/no questions about yesterday vs. continuous real-time ratings) or the ceiling effect. This is the most likely reason for the conflict, and it appears only in the main text.

This missing evidence (methods sections, result tables, and authors' own explanations of the conflict) is what retrieval over the full papers (RAG) should provide in Assignment 2.

## 6. Use of AI tools

I used Claude Code (Anthropic) to help me understand the repository structure and evaluation workflow. The LLM evaluated was Qwen 2.5 7B, run locally through Ollama. I checked the gold labels against the papers, including sections, tables, and numbers, and reviewed the manual scores and failure-case analysis. I take responsibility for those labels, scores, and analysis
