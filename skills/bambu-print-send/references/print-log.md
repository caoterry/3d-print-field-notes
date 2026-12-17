# Print-log entry

Use the project's own log and format when it has one; match its language and the shape of earlier entries. Use this template only when there is none. Append, don't rewrite: earlier entries are the record later sessions rely on.

The log exists so that the next session can answer, without asking the user: what was printed, from which file and settings, on which spool, what the nozzle holds now, how long it really took, and what the user thought of it. Write facts you saw, say where each came from, and mark what is unverified or still unknown.

## Template

```markdown
**<Model name> (<source and model ID>, profile <profile ID>): sent <date time>, <status: printing / finished / failed>.**
Go-ahead: "<the user's words>" (<said here / relayed by ...>). Purpose: <what it's for>. Color: <color, material>.

- File: `<name as downloaded>` (<bytes> bytes, sha256 <first8>…<last8>), downloaded <date time> by <the user>. Original kept at <durable location>. Profile uploaded by <name>, <not> the model's author.
- Profile as published: <printer>, <process preset>, <filament>, <plate>; author changed <keys>. Page numbers: <time> / <grams>.
- Changes made: <Adapt Settings to printer/nozzle>; process <preset>; <each changed value, old → new>; <scale>; <paint stripped / instances added / plate chosen by name>.
- Spool: <slot> <filament> because <reason, e.g. oldest of this filament>; Auto Refill <on/off, group>. Remaining before the job: <value and source>.
- Purge: nozzle held <previous filament>; did <none / N skirt loops / manual purge>; cost <grams, minutes>.
- Slice (Studio): <total time> (prepare <t>, print <t>) / <length m> / <grams> (support <grams>) / <layers> layers / <height> mm / <filament changes> / warnings: <none or text>. CLI pre-slice: <numbers or "not done">.
- Printer before sending: idle, previous job Finished; live camera showed an empty plate (<time>); AMS <slot: filament, ...>; humidity <value>.
- Send dialog: job name `<name>`, plate <type>, filament <n> → <slot>, Auto Refill <on>, Timelapse / Bed Leveling / Flow Calibration <left at defaults or changed>.
- After sending: Device page showed <job> at 0/<layers> layers, ETA <time>. Speed mode: <Standard / Silent, who switched, when>.
- Screen: full-screen control <from–to, minutes, what for>; everything else in the background. First layer not watched.
- Told the user: <numbers, colors, purge plan, likely spool switch, support removal tips>.
- Nozzle now holds: <filament>, so the next lighter job needs a purge.
- Result (fill in later): finished <time / unknown>; underside <clean / grey / not checked>; supports <easy / hard>; the user's verdict "<their words>".
```

## Notes

- **Quote the go-ahead exactly.** It's how a later reader can tell "print" from "could we print?".
- **Record the reason for the spool choice,** not just the slot. The next job re-decides from the reason, never from the slot.
- **Record what the nozzle holds** at the end of every entry, including failed jobs.
- **Corrections:** when you learn something in an entry was wrong, fix the entry in place and add a dated line saying what changed. Don't leave the wrong text standing with "obsolete" beside it.
- **Planning notes vs send log:** if the project keeps decisions and status in one place (a queue) and sent jobs in another, a job held at a gate gets a dated line in the planning notes only; the send log gets an entry once something is actually sent. After a send, update the item's status line too.
- **Held jobs:** one line is enough: what was asked or relayed (quoted), which gate stopped it, numbers produced, the question asked.
- **Keep personal data out** unless the project's log already holds it: no account names, serial numbers, order details.
