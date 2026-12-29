# Your own rules for the commands: examples

No command reads this file. It shows the kind of rules you can set.

`/o`, `/op`, `/o1`, `/a` and `/i` read `profile.md` in this folder first, if it exists, and its rules win where they differ from the commands' own. The hand-overs (`/h`, `/hf`, `/hx`) read it where it matters to them: where hand-over files and exports go, what may not be exported, and whether `/hf` may open a new chat. Without a `profile.md`, the commands use their own rules only.

To set rules: create `profile.md` in this folder, copy into it only the lines you want from the examples below, and change them to fit your computer. Don't copy this whole file.

```text
- Risky work (R) also covers: anything in ~/Documents/clients.
- Sensitive places: ~/Documents/clients and ~/Finance. Helpers only read there, with READ, and personal details go nowhere the brief doesn't name.
- Heavy jobs (builds, tests, conversions) run one at a time, as nice -n 10 <command>.
- Helpers at once: cap 3 (capacity.sh --cap 3).
- Reviews by the other top model (Fable): ask me first. If I say no, use Sonnet at xhigh and say so in the answer; for risky work (R) or private files, ask me what to do instead.
- Before anything changes on this computer: claim the work on my task list with <your claim command>, and close the claim at the end. Helpers never touch the list.
- Routing log: ~/claude-routing.md.
- Scratch files: under /var/tmp, not /tmp.
- Hand-overs (/h, /hf, /hx) for work with no folder of its own: make its folder in ~/handoffs.
- /hf may open the new chat itself where the app can. (Or the opposite: /hf never opens a chat; give me the prompt.)
- Exports (/hx) go in ~/exports. That folder syncs to my laptop, so say so when you hand one over.
- Never export ~/Finance. From ~/Documents/clients, export the hand-over file and the chat, but no copy of the files (--no-copy).
- /i: ~/Documents/clients is private. Check it by looking only: no test copy, no pictures.
- Outside reviews (reviewer letters, /vc, /vg, /vx): nothing from ~/Documents/clients or ~/Finance goes out.
```
