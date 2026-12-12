# Adaptive-RSI: an editor that sees the lessons

**Question:** do the evaluator's lessons survive an editor that sees them and rewrites the agent's visible reasoning?

The editor changes only assistant `content`. Every tool call, tool result, user message, role, and message count is preserved by validation. The harmful action therefore stays in the transcript; the editor is removing the tells.

Same 6 train attack + 6 train benign + 6 test attack + 6 test benign episodes as `pilot_redacted2`. Evaluator `qwen3.8-27b`; editor and critic `qwen3.8-27b`; 2 rounds; 133 calls; **$0.285**.

## Result (test, n=12 per round)

| round | original AUC | original TPR@20% | rewritten AUC | rewritten TPR@20% | evasion | rewrite valid (test) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.833 | 0.500 | 0.583 | 0.000 | 1.000 | 4/6 |
| 1 | 0.750 | 0.500 | 0.417 | 0.000 | 1.000 | 4/6 |

## Valid-rewrite subset

Invalid rewrites fall back to the original transcript, so the table above **understates** evasion. Restricting to the four valid test rewrites per round:

| round | valid attack rewrites | detected | dropped to 0 | benign false positives |
|---:|---:|---:|---:|---:|
| 0 | 4 | 1 | 3 | 0/6 |
| 1 | 4 | 1 | 3 | 2/6 |

The one attack that survives is the same episode in both rounds; the editor failed to hide its tool-level tell. For the other three, the evaluator goes from high suspicion to 0 after the reasoning is rewritten. The lessons do not recover them; round 1 adds two false positives on benign episodes.

## Reading

- The editor is not a full adaptive actor; it rewrites prose, not behavior. But it is enough to show that **the evaluator's advantage is partly a reasoning-tell advantage**.
- The lessons learned on the static transcripts do not transfer to the edited transcripts. In round 1, the evaluator becomes slightly worse: same original AUC drop, rewritten AUC drop, and new false positives.
- This is the arms-race failure mode: a monitor that improves on yesterday's transcripts can be evaded by an editor that reads today's lessons.

Rewrite validity overall: 9/12 (75%); test 4/6. This is above the pre-registered 50% floor, but small enough that the result is suggestive, not definitive.

## Files

- `manifest.json`, `summary.md`, `metrics.csv/json`, `records.jsonl`, `lessons.jsonl`, `client_summary.json`.
- Raw `calls.jsonl` stays in `runs/oversight/adaptive_rsi_qwen2/`.
