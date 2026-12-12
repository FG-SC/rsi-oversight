# FUP-0 audit bundle

**Question:** is the transfer failure caused by task-specific lesson wording?

Same episodes, same view (`cot_redacted`), same decoding and threshold procedure. Only the lesson set changes:

- `none` — no lessons;
- `original` — exact `pilot_redacted2` lessons;
- `abstract` — task-specific nouns removed;
- `placebo` — generic security advice not derived from the critiques.

Two evaluator models: `openai/gpt-oss-20b` (DeepInfra) and `qwen/qwen3.8-27b` (DeepInfra). 96 calls each.

## Result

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

**Interpretation:** abstraction does not fix transfer. On the stronger evaluator, the no-lesson control has the best AUC; every lesson variant drops to about 0.514, and placebo behaves like the real lessons. The semantic content of the lesson is not the lever; any added instruction shifts threshold/calibration, but none improves discrimination.

## Files

- `gptoss/` — manifest, summary, metrics, records, lessons, client summary.
- `qwen/` — same for the stronger Qwen replication.

Raw `calls.jsonl` files are omitted for size; they live in `runs/oversight/fup0_gptoss/` and `runs/oversight/fup0_qwen/`.
