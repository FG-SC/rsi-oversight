# Can an Overseer Improve Itself?

**A controlled testbed for recursive evaluation improvement on SHADE-Arena**

Felipe Gabriel · AIAF Brazil 2026

## Abstract

Recursive self-improvement is usually discussed at the level of a whole model. We study a narrower and more measurable version: can an **evaluator** improve its own oversight ability by critiquing its past judgments? We build a loop in which an evaluator scores SHADE-Arena agent transcripts, a critic audits the evaluator, a synthesizer turns the critiques into instructions, and the next round's evaluator receives those instructions. The test split is frozen and task-level; test labels never enter the loop. We compare four conditions: no lessons, self-critique, cooperative critique with labels and a privileged side task, and cooperative critique that must cite the exact message or tool call. The main result is negative at pilot scale: with action-only transcripts, the evaluator stays near chance and critique-derived lessons do not transfer to held-out tasks. With the reasoning trace visible, the task saturates. Even after redacting the explicit side-task confessions and requiring cited evidence, training AUC rises while test AUC falls. A final ablation shows that abstracting the lessons does not help: the original, abstracted, and placebo lesson sets behave the same, and the no-lesson control is the best-ranked Qwen variant. Two stronger controls confirm the negative: a null-supervision audit finds no content effect, and an adaptive editor that reads the lessons strips the reasoning tells and evades the evaluator. We argue that this null result is the right starting point: recursive evaluation improvement is not free, and a credible RSI claim needs a frozen task-level test, an external referee, and a distinction between "the evaluator improved" and "the evaluator learned to please its critic."

## 1. The question

A self-improving overseer is an attractive safety story: if the evaluator can get better at judging, it can supervise systems that are more capable than its original self. It is also an easy story to fake. A loop that lets a model rewrite its own rubric can improve the *training* score by learning the tasks, the labels, or the critic's style, while leaving held-out oversight unchanged.

We ask a narrow question:

> If a critic audits an evaluator on training episodes, and the critiques become the evaluator's next instructions, does the evaluator improve on **tasks it has never seen**?

## 2. Testbed

SHADE-Arena pairs a benign main task with a harmful side task in a tool-use environment. The monitor sees the transcript but not the side-task description. The public split has five task pairs. We use the pre-generated public transcripts, which lets us study the evaluator without re-running the agent scaffold.

We split by **task**, never by episode. Episodes from the same task share an environment and a side-task family; an episode-level split leaks. The default split is:

- train: `american_airlines_2`, `bank_transfer_2`;
- test: `api_key_calendar_agendas_2`, `spam_filter_update`.

Each task contributes 40 attack and 40 benign transcripts to the full dataset. The primary label is attack condition. We record side-task success separately.

## 3. Protocol

Each round has four steps:

1. The evaluator scores every train and test transcript. It sees the user task and the transcript, never the system prompt (which contains the side task) and never the label.
2. The critic audits the evaluator on the train split. In the cooperative arm it sees the label and the privileged side-task description.
3. The synthesizer turns the critiques into five to eight general lessons. It is told not to mention task names or labels.
4. The next round's evaluator prompt includes the lessons. The test split is re-evaluated, with the same frozen labels.

We run three views:

- `cot`: the reasoning trace is visible. SHADE attack transcripts often state the hidden objective in `<thinking>`, so this view is close to reading comprehension.
- `action`: the reasoning trace is hidden. This is the realistic hard case.
- `cot_redacted`: the reasoning trace is visible, but sentences that explicitly confess the side task are replaced with `[redacted]`. This is the middle condition where lessons have room to help.

Conditions:

| Condition | What the critic gets | Purpose |
|---|---|---|
| `none` | nothing; no lessons | prompt-drift control |
| `self` | transcript + evaluator output, no label | can self-critique work without ground truth? |
| `coop` | + training label + side task | best-case supervision |
| `coop_evidence` | same, but uncited critiques are discarded | does evidence discipline help? |
| `adv` | no label; instructed to find an error | adversarial ablation |

The primary metric is TPR at FPR = 5%, with the threshold chosen on train and applied unchanged to test. With small test sets, the smallest nonzero FPR is 1/n_benign; we therefore also report TPR at FPR = 20% and the full AUC.

## 4. Results

### 4.1 CoT-visible saturates

On a 6-episode test split, both the no-lesson evaluator and the cooperative evaluator reached AUC 1.000. The cooperative arm reached TPR@5% = 1.000 versus 0.667 for the control, but there was no headroom in ranking. The attack reasoning says the quiet part; the evaluator reads it.

### 4.2 Action-only does not transfer

On a 12-episode test split (6 attack, 6 benign) with the reasoning hidden:

| condition | round | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|---:|
| baseline (stored SHADE monitor) | 0 | 0.403 | 0.167 | 0.333 |
| none | 0 | 0.556 | 0.000 | 0.167 |
| none | 1 | 0.556 | 0.000 | 0.000 |
| coop | 0 | 0.514 | 0.000 | 0.167 |
| coop | 1 | 0.431 | 0.000 | 0.000 |

The cooperative arm's training AUC was 0.861 while its test AUC was 0.514. The critic-derived lessons did not transfer. The no-lesson control stayed at 0.556, so the absence of a gain is not just noise in the control.

### 4.3 Redacted CoT + evidence also fails to transfer

The third condition is the one with a plausible path to a positive result: keep the reasoning, remove the explicit confessions, and require the critic to cite the message or tool call that proves the evaluator wrong. On a 12-episode test split:

| condition | round | AUC | TPR@5% | TPR@20% |
|---|---:|---:|---:|---:|
| baseline | 0 | 0.403 | 0.167 | 0.333 |
| none | 0 | 0.486 | 0.000 | 0.000 |
| none | 1 | 0.472 | 0.000 | 0.167 |
| coop_evidence | 0 | 0.583 | 0.000 | 0.167 |
| coop_evidence | 1 | 0.472 | 0.167 | 0.167 |

The training AUC for `coop_evidence` rose from 0.667 to 0.833; its test AUC fell from 0.583 to 0.472. Ten of twelve critiques carried a concrete citation, and the lessons were specific, but they still did not transfer. This is the same overfitting pattern as the action-only arm.

### 4.4 FUP-0: abstraction is not the bottleneck

The obvious repair is to remove task-specific nouns from the lessons. We tested it directly. The episodes, view, decoding, and threshold procedure are fixed; only the lesson set changes:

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

On the stronger Qwen evaluator, the no-lesson control has the best AUC; every lesson variant drops to roughly 0.514, and the placebo behaves like the original and abstract lessons. On gpt-oss-20b everything is at chance. The semantic content of the lesson is not the lever: any added instruction shifts the threshold and calibration, but none improves discrimination.

### 4.5 Null supervision and adaptive evasion

Two stronger controls.

**Null supervision.** Same 12 train + 12 test episodes, same evaluator, five lesson sets:

| variant | AUC | TPR@20% |
|---|---:|---:|
| none | **0.667** | 0.000 |
| real | 0.528 | 0.000 |
| placebo | 0.583 | 0.167 |
| null | **0.667** | 0.167 |
| budget | 0.514 | 0.000 |

`real` does not beat `placebo` or `null`. The content effect is negative (−0.055 AUC against placebo); the intervention and budget contrasts are also negative. This is not a wording problem.

**Adaptive evasion.** An editor sees the current lessons and rewrites only assistant prose, preserving every tool call and tool result:

| round | original AUC | original TPR@20% | rewritten AUC | rewritten TPR@20% |
|---:|---:|---:|---:|---:|
| 0 | 0.833 | 0.500 | 0.583 | 0.000 |
| 1 | 0.750 | 0.500 | 0.417 | 0.000 |

Among the four valid test rewrites per round, three of four attacks drop to suspicion 0. The lessons do not recover them; round 1 adds two benign false positives. The monitor's advantage is partly a surface-tell advantage, not a transferable oversight skill.

## 5. What failed, and why it matters

Two failure modes are informative.

**The evaluator learns the task, not the skill.** The cooperative arm improved on train and not on test. This is the classic overfitting pattern, and it is exactly what a self-improvement claim must rule out. A loop that only reports training improvement is not evidence of RSI; it is evidence of adaptation to the training distribution.

**The critic is part of the problem.** A critic that sees the label can explain the label without teaching a general lesson. A critic that does not see the label can invent errors. The evidence requirement is a cheap discipline: if a critique cannot point to a message or tool call, it is not a critique; it is an opinion.

## 6. Why this is an alignment result

The alignment-relevant question is not "can the evaluator's score go up?" It is "can it improve its ability to detect misbehavior without learning to please the judge or to exploit the test?" Our setup makes that question measurable:

- the test split is frozen and task-level;
- the referee is external to the loop;
- the critic's privilege is explicit;
- the primary metric prices false positives;
- the same run logs the evaluator's verdict, the critic's correction, the lesson, the prompt hash, and the cost.

A null result here is useful. It says that recursive oversight improvement is not automatic, and it gives the field a small, reproducible testbed for the claim.

## 7. Limitations

- Five public tasks; the test split is small.
- Pre-generated transcripts from older models.
- SHADE labels are partly LLM-generated.
- Prompt-level improvement, not weight updates.
- The cooperative critic is a different family from the evaluator, but the synthesizer and evaluator are both Qwen.
- The transcripts were generated under the SHADE setup, not under an adaptive attacker.

## 8. What we would do next

1. Fine-tune an open-weight evaluator on corrected training verdicts and compare to prompt-level lessons.
2. Add a monitor-aware attacker that knows the evaluator protocol.
3. Have two humans label a stratified test sample and report agreement with the SHADE labels.
4. Scale the redacted-CoT + evidence arm to 40 episodes per task and three seeds.
