---
name: op
description: Orchestrator, performance mode. Spends extra effort on resolving uncertainty. Any task above S runs the R way, with Opus and Fable only for the work and the judgment, xhigh to max effort, the chat itself at xhigh for the turn, the open questions listed first, complementary investigations instead of copies, two blind reviews with different jobs. At S the chat does it itself. Runs only when the user types /op.
argument-hint: "[reviewers: c Codex, g Gemini, x Grok] <task>"
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../h/check.py":*)
effort: xhigh
---

# /op: performance mode

The user asked for the orchestrator's performance mode. The task:

$ARGUMENTS

**Reviewer letters.** Only when the user typed /op in this message, with a word right after it that consists only of the letters `c`, `g` and `x`, each at most once, capitals too (`/op x <task>`, `/op cgx <task>`, or `/op cx` as the message's last words): that word isn't part of the task, it names outside reviewers for it (c Codex, g Gemini, x Grok). Read `../o/reviewers.md` (relative to this skill's folder) and do step 1 of its part "Letters with /o and /op" before anything else. In every other case there are no letters and no outside AI is called for them: a plain message under sticky /o (a reply such as `c`, or `x axis is wrong`), and any other command that reads these rules. If such a word stands right after one of those (`/o1 cx`), say in one line that letters work only right after /o and /op, and go on without them.

Hand-over check: !`python3 "${CLAUDE_SKILL_DIR}/../h/check.py" "${CLAUDE_SESSION_ID}"`

If that line says `save`: the chat is large. Do the task as usual; then, before your answer, follow "Save only" in `../h/handover.md` (relative to this skill's folder): update the project's hand-over file, and judge whether a hand-over is a good idea now. If it is, test the file and end with the copy-paste prompt for a new chat, but open none and release no claim; if not, end with one short line saying when it will be. Then record it, also when there was nothing to save: `python3 "${CLAUDE_SKILL_DIR}/../h/check.py" --saved "${CLAUDE_SESSION_ID}"`. Only the user hands over (/h, /hf, /hx). If the line shows a command instead of a result, add that command to your first one.

This skill sets your own effort to xhigh from now until the user's next message. The extra effort goes into resolving what is uncertain, not into more of the same work.

Read `../o/SKILL.md` (the /o rules) relative to this skill's folder, and the local profile it names, and follow them: you are the dispatcher; size the task; route, brief, verify, check and answer as they say; their output-place, brief, capacity, hand-off and Never rules, and their review procedure (blind, frozen version, defects checked by you), apply unchanged. These overrides win over their helper reasons, double rule, review rules and effort limits:

- **Questions first.** Above S, before any research or attempt, write down (in `.scratch` when the task has an output place) the questions the answer depends on: what must be true for the answer to be right, and what could change it. Research only what can change the answer. Stop when each question is answered or plainly marked open in the answer.
- **Fact sheet.** Above S, before the first brief to a helper or an outside reviewer, write down (in `.scratch` when the task has an output place) the facts that would change the answer, taken from the user's latest words, memory and the task's own files: the current situation and how stable it is; what has ended or been ruled out; the user's own premises and goals, in their words; the track record and constraints that bear on the answer; and the current state of related work, so no brief asks for a step that is already done. Mark each line *user said*, *seen in files* (name the file) or *my inference*. A weak number goes in with its source and limits, or stays out; never pass your own estimate off as an observation. A gap that the user could fill in seconds, and that would change the answer, is a question to ask before launching (a few short numbered ones), not an "unknown". Every brief, a review's included, carries the whole sheet, minus what /o's rules on personal or confidential data keep from that helper; what goes to an outside reviewer also follows "What may go out" in `../o/reviewers.md`. Keep it to the facts that change the answer, not everything known: a long sheet steers readers toward your own view. For a task about the user personally, show the sheet and get a yes before any outside review. Why: a brief that left out decisive facts, and passed a rough count of log entries as an observed pattern, gave confident answers built on the wrong premise.
- **Models.** Only Opus and Fable do work or hold judgment. Sonnet and Haiku only collect facts (FIND) and check single facts. READ runs on `opus` or `fable` in sensitive places.
- **Effort.** xhigh for every piece of work and every review; max when xhigh isn't enough. Medium is enough for a FIND that only lists or reads.
- **Who does it.**
  - S: do it yourself. Add one CHECK only when a wrong answer would be costly to undo, or you are unsure; /o's "Which model reviews" picks its model, and it runs at xhigh.
  - M: one attempt: yourself, or DEEP (Fable) when it's hard and you are on Opus, or SOLVE (Opus) for a standalone piece that would crowd your context.
  - L: keep the judgment yourself, or give it to DEEP when the task is hard and you are on Opus; compute the key figures yourself, with a script where one can do it, before you rely on any draft.
  - R: as in /o. The analysis of raw personal or confidential data goes to READ on the other top model at xhigh, and you judge it; you run at xhigh here too.
- **Complementary investigations, not copies.** At M and L, when the open questions need research, give each investigation a different job on the same task: one gathers the evidence for the likely answer, one looks for evidence against it, and, for a change, one examines the implementation risks. Same models and effort as above. A double (two copies of one attempt) runs only when the user writes "double".
- **Reviews.** Two at every size above S, even after a double, each with its own job and both also doing a general sweep:
  - **Facts:** `sonnet`. Recompute every figure, open every source, check every citation and quote.
  - **Reasoning:** the other top model (`fable` when Opus did the judgment, `opus` when Fable did). Attack the assumptions, the edge cases, the missed requirements, and whether the conclusion follows from the evidence.
  Freeze the version, launch them together, each blind to the other, and change nothing until both have returned. Merge their defect lists, check each one yourself, then do your own review. On raw personal or confidential data, both run as READ, never on Sonnet: the facts on the top model that didn't do the analysis, the reasoning on the one that didn't make the judgment.
- **A safety flag** stops its part, as the /o rules say (step 4): no further investigation, attempt or review of it.
- **Agreement isn't evidence.** Check every claim the answer's conclusion rests on yourself, even when the attempt, the investigations and both reviews agree.
- **No outside review without letters.** For outside reviews on top of this mode, the user types reviewer letters (`/op cx <task>`).
- **Routing line and log.** Put `op` first and give your own effort, for example `Routing (op, M; CONTROL Opus 5.6, xhigh): CONTROL → CHECK facts (Sonnet 5.6, xhigh) + CHECK reasoning (Fable 5.2, xhigh)`, and in the routing log write the kind of task as `op: <kind>`.
