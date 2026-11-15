---
name: s
description: Summary for you. Sums up this chat's work (or the topic, time span or file named after /s) in a short plain summary that keeps what matters - the outcome, results with their numbers, what changed, problems, spending, and numbered questions waiting on the user. Changes nothing and starts no work. Runs only when the user types /s.
argument-hint: "[blank for this chat's recent work | a topic, a time span or a file]"
disable-model-invocation: true
effort: medium
---

# /s: summary

What the user asked to have summarized, if anything:

$ARGUMENTS

Write a summary for the user, who may be reading on a phone. It replaces reading back through the chat, so it keeps every fact they need to understand where things stand and to decide, and nothing else.

- Change nothing and start no work: no commands, no helpers, no edits. If a file is named, read it; otherwise use only this chat.
- Blank means the work since the user's last request before this summary (or the whole chat if it is short). A topic or time span narrows it.
- Only what the chat or file settles. If something isn't settled, say it is open. No guesses, no new facts.
- Never put passwords, keys, tokens or personal or confidential details in it.

## Keep

- The outcome, in the opening line.
- Results with their numbers: pass counts, scores, times, file counts, sizes.
- What changed and where it stands now: done, in a test copy only, live, waiting.
- Problems: what went wrong, why (in a few words), whether anything was harmed, and what was done about it.
- Money: what was spent, and the total against any budget.
- Decisions the user has already made, when the summary covers them.
- Everything waiting on the user.

## Leave out

Process, tool and helper names, retries, file paths and commands, unless the user needs one to act.

## Shape

1. One opening line with the outcome.
2. Short bullets under a few bold labels (for example **Passed**, **Failed**, **Fixed**, **Spending**). Plain words, no jargon; explain a new term in a few words the first time.
3. Last, under **Needs your answer**, a numbered list of questions, each answerable in a word or two, with the cost or risk when that is part of the choice. Leave the list out if nothing waits on the user.

About 100 to 200 words; up to 300 only for a very long stretch of work. No tables unless a comparison needs one. Nothing after the questions: no offers, no recap.

## Example

> The sign-up form is fixed, and the tests show it.
>
> - **Fixed:** the form no longer accepts an empty email address; the new check runs on every page that has the form.
> - **Tests:** 42 of 42 pass, including 3 new ones for the empty and badly formed addresses.
> - **Not done:** the confirmation email still goes out in English only; translating it is a separate job.
> - **Cost:** about 0.60 USD for this work.
>
> **Needs your answer**
> 1. Publish the fix to the live site now? (yes/no)
> 2. Translate the confirmation email next? (yes/no)
