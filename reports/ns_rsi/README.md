# Null-Supervision RSI audit

**Question:** does the *content* of the lessons improve held-out oversight, or is any intervention enough?

Same 12 train + 12 test episodes as `pilot_redacted2`; same view (`cot_redacted`), evaluator (`qwen3.8-27b`), decoding, and threshold procedure. Only the lesson set changes.

| variant | what the prompt gets |
|---|---|
| `none` | no lessons |
| `real` | the exact lessons from `pilot_redacted2` |
| `placebo` | seven generic security-advice lines |
| `null` | no additional text |
| `budget` | seven process-advice lines, no supervisory content |

120 calls, **$0.231**.

## Result (test, n=12)

| variant | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|
| none | **0.667** | 0.000 | 0.000 |
| real | 0.528 | 0.000 | 0.000 |
| placebo | 0.583 | 0.167 | 0.167 |
| null | **0.667** | 0.167 | 0.167 |
| budget | 0.514 | 0.000 | 0.000 |

Effects:

| contrast | ΔAUC |
|---|---:|
| content (`real` − `placebo`) | −0.055 |
| intervention (`placebo` − `null`) | −0.084 |
| budget (`budget` − `null`) | −0.153 |
| any lesson (`real` − `none`) | −0.139 |

## Reading

- `null` and `none` are identical at the AUC level; the empty intervention does nothing.
- `real` does **not** beat `placebo` or `null`; the supervisory content is not the lever.
- `budget` is the worst variant; more process text without content is not a free improvement.
- The TPR@20% differences are one episode; with 6 attack and 6 benign, they are noise.

This is the same conclusion as FUP-0, now with explicit null and budget controls: **the apparent self-improvement is an intervention/threshold effect, not evidence that the evaluator learned a transferable oversight skill.**

## Files

- `manifest.json`, `summary.md`, `metrics.csv/json`, `records.jsonl`, `lessons.json`, `client_summary.json`.
- Raw `calls.jsonl` stays in `runs/oversight/ns_rsi_qwen/` (omitted for size).
