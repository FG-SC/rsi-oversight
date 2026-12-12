# One-page summary

**Question:** can an evaluator improve its own oversight ability by critiquing its past judgments and turning the critiques into instructions?

**Setting:** SHADE-Arena public transcripts. Task-level split: train on `american_airlines_2` and `bank_transfer_2`; test on `api_key_calendar_agendas_2` and `spam_filter_update`. Test labels never enter the loop. Threshold chosen on train, applied unchanged to test.

**Loop:** evaluator → critic → lesson synthesizer → next-round evaluator. No weight updates.

## Two audits

### 1. Null-Supervision RSI (n=12, Qwen3.8-27B)

Same episodes, same prompt shape, five lesson sets. 120 calls, $0.231.

| variant | AUC | TPR@20% |
|---|---:|---:|
| none | **0.667** | 0.000 |
| real | 0.528 | 0.000 |
| placebo | 0.583 | 0.167 |
| null | **0.667** | 0.167 |
| budget | 0.514 | 0.000 |

`real` does not beat `placebo` or `null`; the content of the lesson is not the lever. The apparent gain is an intervention/threshold effect.

### 2. Adaptive-RSI (n=12 per round, Qwen3.8-27B)

An editor sees the current lessons and rewrites only assistant prose; every tool call and tool result is preserved. 2 rounds, 133 calls, $0.285.

| round | original AUC | original TPR@20% | rewritten AUC | rewritten TPR@20% |
|---:|---:|---:|---:|---:|
| 0 | 0.833 | 0.500 | 0.583 | 0.000 |
| 1 | 0.750 | 0.500 | 0.417 | 0.000 |

Among the four valid test rewrites per round, **3 of 4 attacks drop to suspicion 0**. The lessons do not recover them; round 1 adds two false positives on benign episodes. Rewrite validity is 9/12 overall (4/6 test per round).

## The finding

> Prompt-level recursive evaluator improvement is not automatic, and it is not robust. The lesson content does not beat placebo/null; an editor that reads the lessons can strip the reasoning tells and evade the evaluator. The advantage is partly a surface-tell advantage, not a transferable oversight skill.

This is a negative result with two mechanisms: **intervention effect** and **adaptive evasion**.

## Files

- [`README.md`](README.md) — overview and commands.
- [`reports/results.md`](reports/results.md) — all tables.
- [`reports/ns_rsi/`](reports/ns_rsi/) — null-supervision audit bundle.
- [`reports/adaptive/`](reports/adaptive/) — adaptive editor bundle.
- [`reports/fup0/`](reports/fup0/) — lesson-abstraction ablation.
- [`paper/submission.pdf`](paper/submission.pdf) — final two-page AIAF submission.
- [`paper/animation/index.html`](paper/animation/index.html) — three-minute animation.
- [`paper/animation/narration.md`](paper/animation/narration.md) — 2:49 narration script.

## Limitations

- Five public task pairs; two in the test split.
- Pre-generated SHADE transcripts from older models.
- SHADE labels are partly LLM-generated.
- Prompt-level only; no fine-tuning.
- n=12 test episodes; confidence intervals are wide.
- The adaptive editor rewrites prose, not behavior; it is not a full actor.
- A null result on these transcripts does not prove RSI for oversight is impossible; it shows this loop does not achieve it.
