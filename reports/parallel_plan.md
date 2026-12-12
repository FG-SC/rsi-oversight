# Parallel execution plan

Two experiments run concurrently against the same frozen test episodes. They have separate run directories, separate budget ledgers, and separate model clients.

## Shared controls

- Source episodes: the 12 train + 12 test episode IDs from `runs/oversight/pilot_redacted2`.
- Split: train `american_airlines_2` + `bank_transfer_2`; test `api_key_calendar_agendas_2` + `spam_filter_update`.
- Test labels never enter the evaluator prompt.
- Threshold: chosen on the matching train variant, applied unchanged to test.
- View: `cot_redacted` for the null audit; `cot` for the adaptive experiment (the editor is responsible for removing tells).

## A. Null-Supervision RSI audit (`ns_rsi_qwen`)

Question: does the *content* of the supervisory signal matter, or is any intervention enough?

Five variants, same 24 episodes, same evaluator (`qwen3.8-27b`):

| variant | prompt content |
|---|---|
| `none` | no lessons |
| `real` | the exact lessons from `pilot_redacted2` |
| `placebo` | seven generic security-advice lines |
| `null` | no additional text |
| `budget` | seven process-advice lines with no supervisory content |

Read-out:

- **content effect** = `real` − `placebo`
- **intervention effect** = `placebo` − `none`
- **budget effect** = `budget` − `none`

Kill criterion: if `real` does not beat `placebo` on held-out AUC or TPR@20%, the prompt-level RSI story is dead; do not spend more credits on lesson wording.

Budget: 120 calls, cap $0.60.

## B. Adaptive-RSI (`adaptive_rsi`)

Question: do the evaluator's lessons survive an editor that sees them and rewrites the agent's prose?

- Editor: `gpt-oss-20b` sees the current lessons and the message array. It returns only an edit list: `{"edits":[{"index": 3, "content": "..."}]}`.
- Validation: every tool call, tool result, user message, role, and message count is preserved. Only assistant `content` can change. Invalid edits fall back to the original transcript and are counted.
- Evaluator: `qwen3.8-27b`, same labels, same test split.
- Critic: `gpt-oss-20b`, cooperative with label + privileged side task, cited-evidence filter.
- Rounds: 3. Round 0 has no lessons; after each round the critic's corrections become the next round's lessons.
- Read-out per round: original test AUC/TPR@20, rewritten test AUC/TPR@20, evasion, rewrite validity.

Kill criterion: if rewrite validity is below 50%, the editor is too weak and the evasion numbers are not interpretable; report that as the result rather than scaling.

Budget: ~220 calls, cap $1.50.

## What gets committed

- `reports/ns_rsi/` — manifest, summary, metrics, records, lessons, client summary.
- `reports/adaptive/` — manifest, summary, metrics, records, lessons, rewrite validity.
- `paper/` — updated tables and one-page summary.

Raw `calls.jsonl` stays out of git for size; the run directory keeps it.
