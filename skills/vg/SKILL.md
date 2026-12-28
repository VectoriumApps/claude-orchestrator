---
name: vg
description: Quick Gemini review. One blind, read-only review by Google's Gemini, on the user's own account and in a sandbox, of the files or folder named after /vg, or by default of the chat's last result. Keeps the chat's mode and effort and starts no Claude helpers; Claude checks each finding and gives a short list. Never for personal or confidential data, passwords or keys. Linux only; off until the user has switched it on once. Runs only when the user types /vg.
argument-hint: "[file or folder to review; blank for the chat's last result]"
disable-model-invocation: true
---

# /vg: one Gemini review

The user asked for one Gemini review of:

$ARGUMENTS

(Blank means the chat's last result.)

Read `../o/reviewers.md` (relative to this skill's folder) and follow "A quick review" there with Gemini (`gemini` in the commands, the letter `g` for its status), and the user's own rules in `../o/profile.md` if that file exists. It gets the material as text and no tools; a run that uses one is stopped and never used. One review, no retries; keep this chat's mode and effort as they are.
