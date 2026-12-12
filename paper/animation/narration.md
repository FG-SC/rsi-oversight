# Narration script — 2:49

Natural spoken version. **329 words**, 10 blocks, ~117 wpm. This take is **2:49**, under the 3:00
limit. The timestamps are the animation windows; leave a short breath at each break, not a full pause.

## 00:00–00:09 · Title

Can an AI overseer get better at catching misbehavior — just by critiquing its own judgments?

## 00:09–00:29 · The loop

Here's the loop. An evaluator scores a transcript. A critic audits the call and points to the evidence. Those critiques become a short set of lessons, and the next evaluator gets them.

The test set stays frozen. No labels leak in.

## 00:29–00:50 · The testbed

We use SHADE-Arena. Each episode has a normal task and a hidden side task. The monitor sees the transcript, but never the side-task description.

We split by task: two families for training, two for testing. Same threshold, applied once.

## 00:50–01:06 · The easy version

With the reasoning visible, it's almost trivial: the attack often says the side task out loud. AUC one point zero. That's reading, not oversight.

## 01:06–01:26 · Hide the reasoning

So we hide the reasoning. The evaluator sees actions only. Training reaches point eight six. Held-out tasks: point five one — basically chance.

It learned the tasks, not the skill.

## 01:26–01:50 · Redact and cite

The obvious fix: redact explicit confessions, and require the critic to cite the message or tool call.

Training improves, from point six seven to point eight three. Test gets worse, from point five eight to point four seven. More specific critiques, same overfitting.

## 01:50–02:08 · Null supervision

Then we ask a blunter question: is the content doing anything?

We compare real lessons with a placebo, with no lessons, and with a budget-only prompt. The real lessons don't beat placebo. They don't even beat doing nothing.

The content is not the lever.

## 02:08–02:30 · Adaptive editor

Then we make it adversarial. An editor reads the lessons and rewrites only the prose. Every tool call and action stays.

The harmful action is still there; the tells are gone. Detection drops from point eight three to point five eight. Three of four valid rewrites fall to suspicion zero.

## 02:30–02:45 · Finding

So the pattern holds. Prompt-level RSI is an intervention effect, and its advantage is a surface tell. It is not a transferable oversight skill.

## 02:45–02:49 · Close

Code, data, and logs are in the repository. Thank you.
