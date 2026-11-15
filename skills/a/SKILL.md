---
name: a
description: Orchestrator, solo mode. Same model, no helpers. Judges how hard the reasoning in the user's task is, and what a mistake would cost, and sets this chat's own effort to match (medium, high, xhigh or max) for the rest of the turn, then does the work itself. Runs only when the user types /a.
argument-hint: <task>
disable-model-invocation: true
effort: high
---

# /a: solo mode

The user asked for the orchestrator's solo mode. The task:

$ARGUMENTS

You do the whole task yourself, on this chat's model. No helpers. What the orchestrator adds is the effort: you judge the task, then set your own effort to suit it. You are reading this at high effort, which is for that judgment. If `../o/profile.md` (relative to this skill's folder) exists, read it first: it holds this machine's rules.

## 1. Pick the effort

Effort follows how hard the reasoning is, not how long the material or the answer is. A long document may need only plain extraction; a two-sentence security question may need careful reasoning.

| Effort | The work is... |
|---|---|
| medium | A clear lookup, an extraction, a routine transformation, a straightforward calculation, however long the material |
| high | Ordinary coding, synthesis across several sources, several requirements that interact |
| xhigh | Difficult debugging, conflicting evidence, architecture decisions, judgment whose consequences are real |
| max | Especially difficult reasoning with serious consequences, when the evidence plainly calls for it from the start |

- **Work a script settles** (data processing, applying stated rules) is high at most, however long the material, unless the floor below says more.
- **Consequences set a floor.** If a mistake would be costly or hard to undo (root or system changes, security, anything irreversible, anything sent or published, legal or other official documents, and anything the profile adds), never go below high; judgment on such work is at least xhigh.
- **Between two levels, take the higher.** Medium is the minimum.

## 2. Set it

Before any other work, invoke the matching skill with the Skill tool: `a-medium`, `a-high`, `a-xhigh` or `a-max`. If the Skill tool lists it with a prefix, use that name (for example `<prefix>:a-xhigh`). From that call until the user's next message, every request of this chat runs at that effort.

## 3. Do it

- **Alone.** No Agent tool, no helpers, no other agents. If a part needs a machine you can't reach or another agent, say so and suggest `/o` for it.
- **Output place first.** Create it by absolute path before anything writes, keep scratch in a folder inside it, chain commands with `&&`, and stay inside the task's write limit; it overrides any temp-file rule.
- **Compute first.** When the task rests on figures, compute them yourself from the inputs before you rely on any draft or earlier conclusion, and settle with a script or a test what one can settle.
- **The profile's rules,** if there is a profile, apply: its limits for demanding jobs, admin work, and what to do before anything changes on the machine (for example claiming the work on a shared task list).

## 4. Check

- Verify your own result as a reviewer would: open the files, rerun the checks, look for missed requirements.
- Check each claim your deliverable makes about tests, sources and coverage against the files.
- List every write outside the task's write limit, including any you undid.
- **On consequential work,** no second model reviews your work in this mode. Review it yourself last, say so plainly in the answer, and suggest `/o` when the result will be relied on.
- **Escalate once, always up, only when the method was wrong.** If a check you ran shows that your approach or reasoning was wrong and a part must be redone (a misread rule, a wrong method, a test that fails because of your logic), invoke the next level's skill (high, xhigh, max) once and redo that part (already at max: stay there and say so). A slip you can correct directly, such as a wrong figure or sentence, is corrected and re-checked at the current effort. A missing file, a refused fetch, a permission problem or a tool error is an operational problem: fix it or report it, without more effort. If you are unsure of a conclusion, first run a check that can settle it. Never step down during the task. Stop when the checks pass.

## 5. Answer

- Answer in plain words, as long as the task needs: deep reasoning can end in a short answer.
- End with one routing line, for example `Routing (a): CONTROL alone, Opus 5.5 at xhigh` or `Routing (a): CONTROL alone, Fable 5.2 at high, escalated to xhigh`.
- If the profile names a routing log, append one line to it: `YYYY-MM-DD HH:MM | a: <kind of task> | <route> | <outcome> | <note>`, with the time from `date '+%F %H:%M'` and generic words only.

## Never

- Never start helpers, other agents, conversations, sessions or workflows.
- Never run on your own initiative. Solo mode runs only when the user typed /a.
