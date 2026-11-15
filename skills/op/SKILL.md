---
name: op
description: Orchestrator, performance mode. Spends extra effort on resolving uncertainty. Any task above S runs the R way, with Opus and Fable only for the work and the judgment, xhigh to max effort, the chat itself at xhigh for the turn, the open questions listed first, complementary investigations instead of copies, two blind reviews with different jobs. At S the chat does it itself. Runs only when the user types /op.
argument-hint: <task>
disable-model-invocation: true
effort: xhigh
---

# /op: performance mode

The user asked for the orchestrator's performance mode. The task:

$ARGUMENTS

This skill sets your own effort to xhigh from now until the user's next message. The extra effort goes into resolving what is uncertain, not into more of the same work.

Read `../o/SKILL.md` (the /o rules) relative to this skill's folder, and the local profile it names, and follow them: you are the dispatcher; size the task; route, brief, verify, check and answer as they say; their output-place, brief, capacity, hand-off and Never rules, and their review procedure (blind, frozen version, defects checked by you), apply unchanged. These overrides win over their helper reasons, double rule, review rules and effort limits:

- **Questions first.** Above S, before any research or attempt, write down (in `.scratch` when the task has an output place) the questions the answer depends on: what must be true for the answer to be right, and what could change it. Research only what can change the answer. Stop when each question is answered or plainly marked open in the answer.
- **Models.** Only Opus and Fable do work or hold judgment. Sonnet and Haiku only collect facts (FIND) and check single facts. READ runs on `opus` or `fable` in sensitive places.
- **Effort.** xhigh for every piece of work and every review; max when xhigh isn't enough. Medium is enough for a FIND that only lists or reads.
- **Who does it.**
  - S: do it yourself. Add one CHECK only when a wrong answer would be costly to undo, or you are unsure.
  - M: one attempt: yourself, or DEEP (Fable) when it's hard and you are on Opus, or SOLVE (Opus) for a standalone piece that would crowd your context.
  - L: keep the judgment yourself, or give it to DEEP when the task is hard and you are on Opus; compute the key figures yourself, with a script where one can do it, before you rely on any draft.
  - R: as in /o. The analysis of raw personal or confidential data goes to READ on the other top model at xhigh, and you judge it; you run at xhigh here too.
- **Complementary investigations, not copies.** At M and L, when the open questions need research, give each investigation a different job on the same task: one gathers the evidence for the likely answer, one looks for evidence against it, and, for a change, one examines the implementation risks. Same models and effort as above. A double (two copies of one attempt) runs only when the user writes "double".
- **Reviews.** Two at every size above S, even after a double, each with its own job and both also doing a general sweep:
  - **Facts:** `sonnet`. Recompute every figure, open every source, check every citation and quote.
  - **Reasoning:** the other top model (`fable` when Opus did the judgment, `opus` when Fable did). Attack the assumptions, the edge cases, the missed requirements, and whether the conclusion follows from the evidence.
  Freeze the version, launch them together, each blind to the other, and change nothing until both have returned. Merge their defect lists, check each one yourself, then do your own review. On raw personal or confidential data, both run as READ on the other top model, never on Sonnet.
- **Agreement isn't evidence.** Check every claim the answer's conclusion rests on yourself, even when the attempt, the investigations and both reviews agree.
- **Routing line and log.** Put `op` first and give your own effort, for example `Routing (op, M; CONTROL Opus 5.5, xhigh): CONTROL → CHECK facts (Sonnet 5.5, xhigh) + CHECK reasoning (Fable 5.2, xhigh)`, and in the routing log write the kind of task as `op: <kind>`.
