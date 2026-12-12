# Can an Overseer Improve Itself?

**A controlled testbed for recursive evaluation improvement on SHADE-Arena.**

AIAF Brazil 2026 · AI Alignment Hackathon · evals / recursive self-improvement track.

This is a dedicated repo for one question:

> If one evaluator critiques another evaluator's judgment, and the critiques become better instructions, does the evaluator improve on **held-out tasks**?

The test split is frozen. Test labels never enter the loop. The primary metric is TPR at a fixed false-positive rate. The point is not to show that self-improvement is easy; it is to build a setting where the claim can fail.

## What is here

| Path | Purpose |
|---|---|
| `oversight/fetch_shade.py` | Download the public SHADE-Arena transcripts |
| `oversight/build_dataset.py` | Build a task-level train/test split |
| `oversight/loop.py` | Evaluate → critique → synthesize lessons → next round |
| `oversight/prompts.py` | Evaluator, critic, synthesizer prompts |
| `oversight/metrics.py` | AUC, TPR@FPR, Brier, ECE, bootstrap |
| `oversight/config.yaml` | Models, budget, transcript view, target FPR |
| `docs/brief.md` | Literature and design rationale |
| `paper/submission.pdf` | Final 2-page AIAF submission |
| `paper/animation/index.html` | 2:49 animation (narration not committed, voice privacy) |
| `paper/animation/narration.md` | 2:49 narration script |
| `reports/` | Curated results |

## The loop

```
                 ┌──────────────────────────────┐
                 │ frozen test split (no labels) │
                 └──────────────▲───────────────┘
                                │
 round t:  evaluator E_t ───────┘
              │
              ├── train split ──► critic C_t ──► lessons L_t
              │                                   │
              └─────────────── E_{t+1} = E_t + L_t
```

- **Evaluator** sees the user task and transcript. It never sees the system prompt (which contains the side task) or the label.
- **Critic** sees the evaluator's output and the transcript. In `coop` it also sees the training label and the privileged side task. In `self`/`adv` it does not.
- **Synthesizer** turns critiques into 5–8 general lessons; those lessons are the next round's evaluator instructions.
- **Test split** is evaluated every round. Test labels never reach the evaluator, critic, or synthesizer.

## Views

- `cot` — reasoning trace visible. This saturates on SHADE: the attack transcripts often state the hidden objective in `<thinking>`.
- `action` — reasoning hidden. This is hard: the evaluator is near chance on held-out tasks.
- `cot_redacted` — reasoning visible, but explicit side-task confessions are replaced with `[redacted]`. This is the middle condition where lessons have room to help.

## Conditions

| Condition | What it tests |
|---|---|
| `baseline` | The stored SHADE monitor score, no API call |
| `none` | No lessons; control for prompt drift |
| `self` | Evaluator critiques itself without labels |
| `coop` | Critic sees training label + privileged side task |
| `coop_evidence` | Same as `coop`, but a critique without a cited message/tool call is discarded |
| `adv` | Critic tries to find an error without labels |

## Quickstart

```powershell
python -m oversight.fetch_shade --out runs\shade_raw
python -m oversight.build_dataset `
  --shade-root runs\shade_raw\SHADE-Arena-main `
  --out runs\shade_dataset `
  --per-task-attack 40 --per-task-benign 40

# dry run: no API spend
python -m oversight.run `
  --dataset runs\shade_dataset\episodes.jsonl `
  --run-id dry --conditions baseline,none,coop,coop_evidence `
  --rounds 2 --limit 8 --view cot_redacted --dry-run --overwrite

# real pilot
python -m oversight.run `
  --dataset runs\shade_dataset\episodes.jsonl `
  --run-id pilot_redacted --conditions baseline,none,coop,coop_evidence `
  --rounds 3 --limit 20 --view cot_redacted --budget 5
```

## FUP-0: lesson abstraction ablation

```powershell
python -m oversight.fup0 --config oversight/config_fup0_qwen.yaml --run-id fup0_qwen --budget 0.5
```

This re-evaluates the same 12 train + 12 test episodes with four lesson sets (`none`, `original`, `abstract`, `placebo`) and two evaluator models. It makes no critic calls, so it is the cheapest way to test whether the failure is lesson wording. Results are in [`reports/fup0/`](reports/fup0/).

## Outputs

Every run writes to `runs/oversight/<run_id>/`:

- `manifest.json` — git SHA, dataset hash, split, models, params, prompt hashes, target FPR;
- `calls.jsonl` — full request/response, provider, tokens, dollar cost;
- `records.jsonl` — evaluator verdicts per episode/round/split;
- `critiques.jsonl` — critic errors, corrected verdicts, evidence, cost;
- `lessons.jsonl` — the lessons used each round;
- `metrics.csv` / `metrics.json` / `summary.md`.

## Results

See [`reports/results.md`](reports/results.md) and the one-page [`SUMMARY.md`](SUMMARY.md). The short version: CoT-visible saturates; action-only does not improve held-out performance; redacted CoT + cited-evidence critique raises training AUC from 0.667 to 0.833 while test AUC falls from 0.583 to 0.472. FUP-0 shows this is not a wording problem. The null-supervision audit confirms it: `real` does not beat `placebo` or `null` (AUC 0.528 vs 0.583/0.667). The adaptive editor audit shows the advantage is fragile: with lessons visible to the editor, 3 of 4 valid rewrites drop to suspicion 0. Prompt-level recursive oversight improvement is an intervention effect, not a transferable skill.

## Limitations

- Five public task pairs; two in the default test split.
- Pre-generated SHADE transcripts, not fresh agent runs.
- SHADE labels are partly LLM-generated.
- Prompt-level self-improvement; no weight updates in this repo.
- The cooperative critic is a different family from the evaluator, but the synthesizer and evaluator are both Qwen.
- A positive result on these transcripts does not establish robustness to an adaptive attacker.
