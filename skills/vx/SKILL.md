---
name: vx
description: Quick Grok review. One blind, read-only review by xAI's Grok, on the user's own account and in a sandbox, of the files or folder named after /vx, or by default of the chat's last result. Keeps the chat's mode and effort and starts no Claude helpers; Claude checks each finding and gives a short list. Never for personal or confidential data, passwords or keys. Linux only; off until the user has switched it on once. Runs only when the user types /vx.
argument-hint: "[file or folder to review; blank for the chat's last result]"
disable-model-invocation: true
---

# /vx: one Grok review

The user asked for one Grok review of:

$ARGUMENTS

(Blank means the chat's last result.)

Read `../o/reviewers.md` (relative to this skill's folder) and follow "A quick review" there with Grok (`grok` in the commands, the letter `x` for its status), and the user's own rules in `../o/profile.md` if that file exists. It gets the checked files inside the message and no tools. One review, no retries; keep this chat's mode and effort as they are.
