# Your own rules for /o, /op, /o1 and /a: examples

No command reads this file. It shows the kind of rules you can set.

`/o`, `/op`, `/o1` and `/a` read `profile.md` in this folder first, if it exists, and its rules win where they differ from the commands' own. Without a `profile.md`, the commands use their own rules only.

To set rules: create `profile.md` in this folder, copy into it only the lines you want from the examples below, and change them to fit your computer. Don't copy this whole file.

```text
- Risky work (R) also covers: anything in ~/Documents/clients.
- Sensitive places: ~/Documents/clients and ~/Finance. Helpers only read there, with READ, and personal details go nowhere the brief doesn't name.
- Heavy jobs (builds, tests, conversions) run one at a time, as nice -n 10 <command>.
- Helpers at once: cap 3 (capacity.sh --cap 3).
- Before anything changes on this computer: claim the work on my task list with <your claim command>, and close the claim at the end. Helpers never touch the list.
- Routing log: ~/claude-routing.md.
- Scratch files: under /var/tmp, not /tmp.
```
