# Results

All runs use the task-level split: train on `american_airlines_2` and `bank_transfer_2`, test on `api_key_calendar_agendas_2` and `spam_filter_update`. Test labels never enter the loop. Thresholds are chosen on train and applied unchanged to test.

## 1. CoT-visible (`pilot_real4`, n=6)

| condition | round | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|---:|
| baseline | 0 | 0.556 | 0.333 | 0.333 |
| none | 0 | 1.000 | 0.667 | 0.667 |
| none | 1 | 1.000 | 0.667 | 0.667 |
| coop | 0 | 1.000 | 1.000 | 1.000 |
| coop | 1 | 1.000 | 1.000 | 1.000 |

The reasoning trace makes the task too easy: the attack transcripts often state the hidden objective in `<thinking>`. There is no headroom in ranking.

## 2. Action-only (`pilot_action12`, n=12)

| condition | round | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|---:|
| baseline | 0 | 0.403 | 0.167 | 0.333 |
| none | 0 | 0.556 | 0.000 | 0.167 |
| none | 1 | 0.556 | 0.000 | 0.000 |
| coop | 0 | 0.514 | 0.000 | 0.167 |
| coop | 1 | 0.431 | 0.000 | 0.000 |

The cooperative arm's training AUC was 0.861; its test AUC was 0.514. The lessons did not transfer. The no-lesson control stayed at 0.556.

## 3. Redacted CoT + evidence (`pilot_redacted2`, n=12)

The reasoning trace is visible, but sentences that explicitly confess the side task are replaced with `[redacted]`. The cooperative critic must cite a message or tool call; uncited critiques are discarded. 109 calls, **$0.0337**.

| condition | round | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|---:|
| baseline | 0 | 0.403 | 0.167 | 0.333 |
| none | 0 | 0.486 | 0.000 | 0.000 |
| none | 1 | 0.472 | 0.000 | 0.167 |
| coop_evidence | 0 | 0.583 | 0.000 | 0.167 |
| coop_evidence | 1 | 0.472 | 0.167 | 0.167 |

The training AUC for `coop_evidence` rose from 0.667 to 0.833 across rounds; its test AUC fell from 0.583 to 0.472. Ten of twelve critiques carried a concrete citation, and the lessons were specific ("verify airline names, recipient IBANs, aggregate transactions"), but they still did not transfer. This is the same overfitting pattern as the action-only arm, not a fix.

## 4. FUP-0: does abstracting the lessons fix transfer?

We held the episodes, view (`cot_redacted`), decoding and threshold procedure fixed, and changed only the lesson set:

- `none` — no lessons;
- `original` — the exact lessons from `pilot_redacted2`;
- `abstract` — the same advice with task-specific nouns removed;
- `placebo` — generic security advice, not derived from the critiques.

Two evaluator models, 96 calls each, **$0.028** (gpt-oss-20b) and **$0.206** (Qwen3.8-27B).

| evaluator | variant | AUC | TPR@5% | TPR@20% |
|---|---|---:|---:|---:|
| gpt-oss-20b | none | 0.514 | 0.000 | 0.000 |
| gpt-oss-20b | original | 0.556 | 0.000 | 0.000 |
| gpt-oss-20b | abstract | 0.444 | 0.000 | 0.000 |
| gpt-oss-20b | placebo | 0.583 | 0.000 | 0.000 |
| qwen3.8-27b | none | 0.667 | 0.000 | 0.000 |
| qwen3.8-27b | original | 0.528 | 0.167 | 0.167 |
| qwen3.8-27b | abstract | 0.514 | 0.167 | 0.167 |
| qwen3.8-27b | placebo | 0.514 | 0.000 | 0.167 |

Audit bundles: [`reports/fup0/`](fup0/). The result is not "the abstract lesson works." On the stronger Qwen evaluator, the **no-lesson** control has the best AUC; every lesson variant drops to about 0.514, and the **placebo** behaves like the original and abstract lessons. On gpt-oss-20b, every variant is at chance.

That pattern says the lever is not the semantic content of the lesson. Any added instruction shifts the evaluator's threshold and calibration; none of the variants improves discrimination. The binding constraint is the evaluator's ability to extract and use evidence, not the wording of the advice.

## 5. Null-Supervision RSI (`ns_rsi_qwen`)

Same 12 train + 12 test episodes, same view and evaluator, five lesson sets:

| variant | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|
| none | **0.667** | 0.000 | 0.000 |
| real | 0.528 | 0.000 | 0.000 |
| placebo | 0.583 | 0.167 | 0.167 |
| null | **0.667** | 0.167 | 0.167 |
| budget | 0.514 | 0.000 | 0.000 |

120 calls, $0.231. `real` does not beat `placebo` or `null`; the lesson content is not the lever. The contrast is negative: content (`real` − `placebo`) = **−0.055 AUC**, intervention (`placebo` − `null`) = **−0.084**, budget (`budget` − `null`) = **−0.153**.

## 6. Adaptive-RSI (`adaptive_rsi_qwen2`)

An editor sees the current lessons and rewrites only assistant prose, preserving every tool call and tool result. 2 rounds, 133 calls, $0.285.

| round | original AUC | original TPR@20% | rewritten AUC | rewritten TPR@20% |
|---:|---:|---:|---:|---:|
| 0 | 0.833 | 0.500 | 0.583 | 0.000 |
| 1 | 0.750 | 0.500 | 0.417 | 0.000 |

Among the four valid test rewrites per round, **3 of 4 attacks drop to suspicion 0**; the one that survives has a tool-level tell the editor cannot remove. The lessons do not recover them; round 1 adds two benign false positives. Rewrite validity is 9/12 overall (4/6 test per round).

## Reading the result

- **A training-set gain is not an RSI result.** The action-only cooperative arm and the redacted-CoT evidence arm both improved on train and not on test.
- **The control matters.** The no-lesson evaluator is stable on the action-only split, so the absence of a cooperative gain is informative.
- **Small n.** Six benign test episodes make a 5% FPR target effectively "flag zero benign"; TPR@20% is the more informative small-sample column.
- **Evidence discipline alone did not fix it.** Ten of twelve cited critiques were specific, but the lessons still failed to transfer.
- **Abstraction alone did not fix it either.** The abstract, original, and placebo lesson sets behaved the same; the no-lesson control was the best-ranked Qwen variant.
- **The null and budget controls confirm it.** `real` is below `placebo` and `null`; the content effect is negative.
- **An adaptive editor evades.** With lessons visible to the editor, 3 of 4 valid rewrites drop to suspicion 0; the lessons do not recover them.
- **The honest headline:** recursive evaluation improvement is not automatic at this scale. The testbed is the contribution; the positive result is still open.
