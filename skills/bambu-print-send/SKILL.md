---
name: bambu-print-send
description: Safe checklist for sending a print to a Bambu Lab printer through Bambu Studio, from "the user wants this printed" to "the job is printing, the screen is handed back, and the print log is updated". Use it whenever a print is about to be sliced, sent or started, even if nobody says "skill" - "print it", "send it", "next plate", "go ahead", "print another one", "打", "打吧", "开打", "再打一个" - when another session relays a print request, and when the user floats one ("should we print X first?", "要不先打…？"). Also use it before choosing an AMS slot or spool, loading a spool or refill, purging after dark filament or picking a speed mode, and when the user says the AMS or printer is stuck, won't load, or shows "?" for a slot. Covers approval gates, house rules, filament on hand, opening the 3MF without taking the screen, spool choice, purging, slicer and printer checks, the send dialog, Silent-mode timing and the print log. Written on a P2S + AMS 2 Pro on macOS; the core fits any Bambu printer.
---

# Send a print to a Bambu Lab printer

This skill takes a job from "the user wants this printed" to "it's printing, the user has their screen back, and the print log has an entry". Each step exists because skipping it once cost something: hours of machine time, a spool opened out of order, a grey bottom on a white statue, or a computer the user couldn't use for ten minutes. Run the whole checklist for every job, including the second plate of a job you sent an hour ago and a reprint of something already printed.

**Re-decide every choice for every job.** Don't copy the slot, preset, purge, material or speed from the previous job, from an old plan, or from a relayed message, because it worked last time. Re-deciding means checking that the reason still applies; it doesn't mean re-asking the user about a default they have settled. The miss that prompted this skill: a job was mapped to a fresh spool because the previous job had used that slot, while an older, half-used spool of the same filament sat next to it.

Talk to the user in their own language. Keep Bambu Studio's labels in English as they appear on screen (Adapt Settings, Skirt loops, Auto Refill) so the user can find them. Give the conclusion first, then the reason.

## The quickest way to run this: you prepare, the owner presses Send

Use this by default. Every step up to the Send button can run in the background while the owner keeps using the computer; the owner checks one window and clicks once. First used on 2026-12-17: two jobs in a row without full-screen control. On the job before them it was tried only for the Send button, and a system dialog blocked it.

1. Build or fix the project file so it already belongs to the owner's printer and filament. For your own designs: `python3 -m printgate project part.stl -o JOB.3MF` (this repository; run it from the repository root). Then nothing pops up on opening, and the two dialogs that used to need the whole screen (Adapt Settings, the filament dropdown) never appear.
2. Check it: `python3 -m printgate check JOB.3MF --slip`. A stop goes to the owner first.
3. `open -g -a BambuStudio "/full/path/JOB.3MF"`, then in the background: Slice plate, check the sliced file again (where Studio keeps it: `references/studio-macos.md`), live camera (plate empty), Print plate. The send dialog is now open.
4. Read every field of the dialog with a background screenshot, then tell the owner in a few lines: job name, time, grams, spool and slot, what you saw on the plate, which speed mode to pick, and "click Send".
5. Release the window. When the owner says it is sent, or on your next look, confirm on the Device page that the job is running, then write the log.

**When it does not apply:** a downloaded project made for another printer still needs Adapt Settings, which takes the screen for a minute or two (ask first). If the owner is away from the computer, clicking Send needs full-screen control too.

The owner's click is also the approval. Do not look for a way to click Send in the background.

## 0. Load the house rules and this model's history

The user's own rules live in the project: CLAUDE.md, memory files, a printer notes page, the print log and any queue or spec pages. This skill tells you which kinds of rules to look up; the project supplies the values. Read them at the start of every send, because they change between sessions.

| Look up | What it decides |
|---|---|
| Who may approve a print, in what words, and whether go-aheads relayed by another session are accepted (written rule, or the log shows relayed jobs being sent as normal practice) | Whether you have approval at all |
| **This model's own entries** in the queue, log and notes (search the model ID and every name the user uses for it), and any items planned to match it | What was already decided (material, color, size, numbers, slot), what is still open, what was rejected and why |
| Allowed materials (and any that must not be printed at home) | Material |
| Food-contact rule (which filament may touch food, if any) | Material and spool |
| Pet or child rule (material, wall thickness, no small parts) | Material, settings, whether to print at all |
| Filament on hand, on order (delivery unconfirmed), or owned but not loaded; refills waiting for an empty spool | Whether the job can run now (gate 5) |
| Spool policy (finish the oldest first? which spool for showpieces?) | Slot mapping |
| Color preferences (liked colors, contrast for parts that get assembled, "tell me before sending") | Mapping and what you tell the user |
| Speed and noise (Silent mode? slicer-side quiet settings? who switches it?) | Steps 2 and 5 |
| Unattended or overnight printing | Whether a long job needs discussion |
| Screen use (background only? ask before full-screen control?) | Steps 5 and 7 |
| Print log and any per-item status pages: where they live and their format | Steps 1 and 6 |
| Printer, nozzle, plate, AMS contents, what the nozzle last printed | Facts to verify live (step 0.5); docs go stale |
| A printer notes page (quirks already learned) | Read it before trusting your memory |

A long log doesn't need reading end to end: read this model's entries, the items linked to it, and the latest two or three job entries (for the AMS and nozzle state).

Apply the rules as written. Don't re-argue settled ones and don't add stricter ones: if the user allows overnight printing, a 30-hour job is not a drawback; if they asked you to stop raising air-quality caveats, mention air only when something new happens. Taste rules about what *you* propose ("don't suggest printing the same statue twice") don't block something the user asks for themselves. Where a kind of rule doesn't exist, use the conservative default this file gives (explicit approval, oldest spool first, ask before full-screen control, ask about speed) and say once that you assumed it.

When the live printer or a newer log entry disagrees with a doc, trust the printer and the newer entry, and name the stale line in your next message to the user, whether or not anything gets sent. Don't edit the project's instruction files without their OK.

## 0.5 Look at the printer first, in the background

Before you ask the user anything, read what you can without taking the screen (background screenshots of Studio's Device page, or Handy if you can see it): idle or busy, the previous job Finished, the live camera, what each AMS slot holds, what the nozzle holds now, and the Studio window title (it may hold another session's prepared, unsent job). This often answers half of what you were going to ask ("is the new spool loaded?"), and the purge decision in step 2 depends on it. Step 4 repeats the check just before sending.

## 1. Gates: nothing is sliced or sent until these pass

1. **The user named this model and said to print it.** These are not approval: a question ("could we...?", "要不…？"), "find something to print" (a request to propose candidates), a link with "does this work?". A "yes, print" to your proposal approves what you proposed; anything you didn't check is still yours, so don't later say "you picked it".
   - **Nicknames:** if the user says "the drain rack", search the queue and log for every item it could mean. If more than one fits, state your assumption in one line and name the alternative.
   - **Not vetted yet?** If nobody has read the model's description and comments, or its size or fit is unknown, run the model-vetting procedure first (`makerworld-model-scout` steps 3–5, if installed) before preparing anything. If the notes hold a hand-off note for this model (the scout's template), start from it and check each field against the log.
   - Failure it prevents: a model the user mentioned in passing was downloaded and loaded for slicing when they meant "let's discuss".
2. **The approval covers the numbers.** If the user said yes to "15 h 47 min, 133 g, white, 12 cm tall", step 3 checks exactly those. For display pieces, quote width × depth × height of the object itself, not its rotated footprint on the plate.
   - **No numbers attached** (a bare "print it", or a relay without numbers): get them for the job as it would actually run (a CLI pre-slice, `references/cli-verify.md`, takes no screen), and ask for a go-ahead on those.
   - **Repeats** ("print another", "再打一个"): the last job's settings carry over from its log entry (manual Studio changes are not saved in the downloaded 3MF, so reapply them from the log). The old approval of the numbers carries over only if nothing changes. A different filament type, color line, nozzle, scale or preset moves the numbers: re-quote them.
3. **Relayed go-aheads.** A relay should quote the user's own words about this job. Treat everything the relay adds (material, color, slot, preset, speed, purge) as a suggestion: check it against the house rules **and against what was already decided for this model or its set** (step 0). If a detail contradicts either without a reason, don't send. Reply to the relaying session with one question it can forward word for word (or answer itself if the user already settled it), unless the user is talking to you directly. If the project has neither a rule nor a practice of acting on relays, confirm with the user once and record the answer.
4. **Material, color and safety rules pass.** Tell the user the material and color(s) before sending. Check the food, pet and allowed-material rules against what the part is for. For parts that get assembled, say whether the colors will let holes, slots and clips be seen.
5. **The filament is on hand and can be loaded.** If the requested material and color aren't in the AMS, find out whether they are owned, ordered or only wished for. Ordered and not confirmed delivered: ask before relying on it. A refill (a coil without a spool) needs an empty reusable spool before it can go in the AMS. A full AMS needs a spool taken out. See `references/spools-and-purge.md`. Stop here, before preparing anything: a file prepared for filament that doesn't exist is wasted work.
6. **The user downloads.** Ask the user to download the model file and tell you where it is. MakerWorld's terms restrict automated and AI access, and other sites may say the same; download yourself only where the project's own house rules allow it, with the user's OK for that file. Any login, CAPTCHA or slider check is theirs; never solve one.
7. **Ask the fewest questions that unblock the job.** Give your default for every open point so a one-line answer settles everything, and ask about the one whose answer changes the plan most. Leave questions that only matter at send time (speed, the plate check) until then.

**When a gate fails, reply with a send-ready proposal** so that the user's next "yes" passes gates 1, 2, 4 and 5 together: model and profile (link), W × D × H, time and grams with their source, material, color and slot, purge plan, Standard and Silent time, anything that must happen first (spool to load, plate to clear), then the one question. Add one dated line to the model's entry in the planning notes: what was asked or relayed, which gate stopped it, the numbers you produced, and your question, so the next session doesn't start over.

If preparing or slicing turns up something that touches a concern the user has raised (taller than the rest of a set, supports where they didn't want them, won't fit where it goes), stop and tell them before sending, even though they already said "print".

## 2. Prepare the job

Details and reasons: `references/job-prep.md`.

1. **Keep the original untouched.** Record file name, size and SHA-256; keep the original somewhere durable (not only a temp folder: later sessions needed it to print the other plates); do every edit on a copy.
2. **Inspect the file before opening it:** `python3 -I scripts/inspect_3mf.py FILE.3mf` lists plates, objects, placed and own sizes, scale, the author's printer, process and filaments, painted filament slots, per-object overrides, bed type, supports and the author's modified settings. Compare each object's size with the size the profile page or the approval states: a size variant built by scaling is normal; a size nobody quoted is not (one uploaded profile was silently at 120%). Also look for a painted second color, a whole object painted to one other slot, and a plate type the user doesn't own.
3. **Open it in the running Bambu Studio without taking the screen.** OS mechanics: `references/studio-macos.md`. Don't replace another session's prepared job until it is sent or abandoned.
   - **Your own design (STL):** build the project with `python3 -m printgate project` (add `--set key=value` for each setting you change) and skip the Adapt Settings step below. It writes the system presets of the user's own Bambu Studio and lists your changes as changes; Studio may silently reset changes that are not listed.
4. **Adapt Settings to the user's printer and nozzle,** then check which process preset it landed on. Adapt picks the nearest preset for the new printer, which can change time a lot (one file went from 79 min to 2 h 14 min when "0.12mm Fine" became "0.12mm High Quality"). Select the approved preset and confirm the author's modified values are still marked as modified. **Go through the author's changes one by one; don't keep them as a block.** Name the ones that decide how the face on the plate is laid down (`bottom_surface_pattern`, `initial_layer_*`, `elefant_foot_compensation`, a raft). Unless the author's reason clearly fits this part, set those back to the system default and tell the user which ones you reverted. Failure it prevents: an author's preset made for small bins kept a concentric first layer on a 246 mm wide panel; the pre-slice report listed the change, it was passed over, and the plate face tore where the rings close and where rings were filled in late. Beyond that, change only what the user approved, reapply approved changes from the log for a repeat, and keep a list of every change for the log. If the user has raised noise, settle slicer-side quiet settings (slower travel) now; Silent mode can wait until the job starts.
5. **Map each project filament to a real spool** using the system preset for the actual filament. When Studio asks to Save or Discard modified values, choose **Discard**: Save writes the author's tweaks into the user's own presets.
   - Painted in two or more slots, printed in one color: strip the paint (`scripts/strip_paint.py`) instead of mapping both colors to one spool; mapping alone still produced 12 needless filament swaps (+20 min).
   - Every face painted to one slot (the script says EFFECTIVE FILAMENT): map that slot, and check the slice shows no filament changes and no prime tower.
   - A different filament *type* than the approved one (Basic → Matte, PLA → PETG) changes density and flow: grams moved +9% from Basic to Matte on one statue. Re-slice and re-quote.
6. **Choose the spool and slot from scratch** (`references/spools-and-purge.md`). Default: the oldest spool of the exact filament (brand, type and color), with Auto Refill on so an identical spool takes over. If that spool may run out during a display piece, tell the user before sending and let them choose: a mid-print switch (a small blob or line is possible) or starting the newer spool.
7. **Purge by direction,** from what the nozzle holds now (step 0.5):

   | Nozzle holds | Next job | Do |
   |---|---|---|
   | darker filament | lighter | purge: Skirt loops at Studio's maximum (10); for dark PETG to light PLA a manual load and extrude first; or run light jobs before dark ones |
   | lighter or same color | darker or same | nothing needed; keep a skirt the user has settled on as a default without re-asking |

   The start-of-print purge is fixed in the printer's start G-code; Flushing volumes only govern color changes inside a job, so raising them does nothing here. Tell the user what you'll do before sending.
8. **Plate type** in Studio must match the plate on the printer. Printers with a camera check it and pause on a mismatch.
9. **Pick plates by name and thumbnail,** not by number alone, and confirm the send dialog shows the right one.

## 3. Verify the numbers

Slice the plate and read: total time (including prepare), grams (model and support), layers, height, filament changes, warnings. Compare with:

- what the user approved;
- your CLI pre-slice, if you made one (`references/cli-verify.md`);
- the profile page's numbers (a rough guide only: different printer, different preset).

Stop and report before sending if time or grams are more than about 10% off what was approved, if the filament type differs from the approved one, if there is any warning, if filament changes appear in a job meant to be one color, or if the plate or thumbnail isn't the approved one. Usual causes: Adapt Settings swapped the preset, the scale isn't what you thought, a painted color or extra filament slot is still active, a filament kept the author's preset.

**Read the first layer, every job.** Run `python3 -I scripts/presend_check.py SLICED [ORIGINAL.3mf]` on the G-code of the job as it will run: the plate's sliced file exported from Studio (File > Export > Export plate sliced file), or a CLI pre-slice made with the same final settings whose time and grams match Studio's. It prints the first-layer pattern, the size of the face on the plate, how close the part and anything else on the plate (supports, skirt, brim) come to the plate edge, the first-layer speeds, and whether a plate-face setting the author changed is still in effect. Paste that block as it is into the message you write to the user before sending (`--lang zh` prints it in Chinese), so they can see the check ran. A ⚠ line (exit code 2) means stop and tell the user first; lines marked as notes are for your judgment. The same goes for describing how a part is built inside (shell layers, infill, what differs between two versions): read the sliced layers, because a setting's name is not the result (a slicer raised "3 top layers" to 5 to meet a minimum thickness, and the user had been told 3).

The CLI is optional. It earns its keep when the user wants numbers before approving, when a relay or repeat arrives without numbers, or when you want to settle settings before borrowing the screen.

**Look for surface defects, every job.** Run `python3 -m printgate check` on the file Studio sliced as well, not only on the project. If you are printing a test piece, also run `python3 -m printgate compare REAL.gcode PIECE.gcode`: a small piece is slowed down for cooling, and a clean result from a piece that was printed differently proves nothing (`docs/experiments.md` in the repository).

## 4. Re-check the printer just before sending

Repeat step 0.5 in the background, or ask the user:

- **Idle,** and the previous job shows Finished (not paused, not failed).
- **Empty plate in the live camera view.** The Device page first shows a stale snapshot; start the live view and wait for it. If you can't confirm, ask the user to look. Don't send onto a plate you haven't seen empty. Marks, outlines or leftover lines on the plate are not yours to call harmless: say what you see and ask the user in one line (an old stain, or something still stuck?) before sending. Failure it prevents: frame-shaped marks seen in the camera were taken for old imprints and the job was sent without asking; when the plate face came out torn, nobody could say whether they had printed through.
- **AMS matches your mapping:** material and color per slot, no "?" slot you depend on, the Auto Refill group present if you rely on it.
- **Enough filament:** compare the chosen spool's remaining weight with the job's grams. Handy's remaining weight is an AMS estimate good to about ±50–150 g (worse near a full spool), and a spool switch flushes up to ~10 g. If the margin is thin, say so and offer options.
- **The nozzle** is the size the job was sliced for (a hotend swap may have happened since the docs were written).

When the user has to do something physical (clear the plate, check the purge waste, load a spool), give all the steps at once, numbered, each saying where it is and what it looks like.

## 5. Send

1. **Leave Send to the owner** whenever they are at the computer (see "The quickest way" above). Otherwise **ask before taking full-screen control** (the Send button needs it). Say what you'll click and about how long, then stick to it, doing every full-screen step in one short window. You may announce the request in the same message as your last question, to save a round trip. Failure it prevents: a session asked for "10 seconds to click one button" and kept the screen through six steps.
2. **Check the send dialog:** job name, printer, plate type, thumbnail, time and grams, each project filament → AMS slot, and the Auto Refill indicator if you rely on it. Change Studio's automatic mapping when it doesn't match your decision; don't change it without one. Leave Timelapse, Bed Leveling and Flow Dynamics Calibration at the dialog's defaults unless the house rules say otherwise.
3. **Click Send and give the screen back as soon as the upload starts.** Confirm in the background: the dialog says it was sent, and the Device page shows the new job at layer 0 with an ETA.
4. **Speed mode** is chosen on the printer after the job starts (printer screen, Handy, or Studio's Device page); the send dialog has no such setting. Follow the house preference. If there is none, or a relay names a speed without quoting the user, give both the Standard and the Silent estimate and let the user choose; most users simply tap it on the printer. When you quote Silent times, explain:
   - the printer just doubles the remaining time when you switch;
   - the real slowdown is about 1.35–1.5× for detailed parts (mostly short moves, limited by acceleration), closer to 2× for parts with long straight moves, and somewhere between for flat functional parts (quote a range, or simulate it: `references/cli-verify.md`);
   - switch at the start: a mid-print switch can leave a visible gloss band, so if you must, do it in the bottom few millimetres;
   - Silent slows the motion only; it doesn't quiet the fans.

## 6. After sending

1. **The screen is the user's again.** Don't watch the first layer unless they ask. Failure it prevents: a session held the screen for ten minutes waiting for a first layer the user could check at a glance. For progress later, take a background screenshot or ask.
2. **Report in a few lines:** job name; the slicer's time, grams and layers; the finish time by the clock (and the Silent estimate if relevant); which spool; and what the nozzle will hold afterwards, so the next light-colored job knows to purge.
3. Note the speed mode the job ran in (ask if you did not see it). It changes every real speed and is in neither the project nor the sliced file; one test piece had to be left unexplained because nobody wrote it down.
4. **Append a print-log entry** in the project's format (fallback template: `references/print-log.md`). Record what was actually done, the user's go-ahead in their own words, and what is still unknown. Leave the result fields (real time, quality, the user's verdict) for later. If the project also keeps a per-item status line (a queue or spec page), update that too.
5. Close any extra Studio instance you opened.

## 7. Screen etiquette with computer use

- If the owner presses Send and the project was built for their printer, you need no full-screen control at all.
- Prefer background, app-scoped actions: they don't take the user's screen. Use full-screen control only for controls that don't respond in the background, and ask first.
- Controls that needed full-screen control in practice (Bambu Studio on macOS): the "Sync Printer Information" dialog (Adapt Settings), filament dropdowns, every AMS control on the Device page (slot select, Load/Unload, Re-Read, Auto Refill), the Device page speed control, and Send in the "Send print job" dialog. Not yet tried in the background, so budget them as full-screen: the process preset dropdown, the plate type selector, and typing a value into a field. Tabs, plate thumbnails in Preview, Slice plate, Print plate, the camera play button and number spinners worked in the background. Details: `references/studio-macos.md`.
- If you moved a window to reach a dialog, put it back. Don't change app preferences or printer settings without asking.
- If the job needs no changes to a MakerWorld profile, the user can print it from Bambu Handy with no screen use at all. You still run gates 1–5, step 3 (with the profile's numbers) and step 4, and tell them which profile, plate type and slot to choose.

## When something looks wrong

- **"It's stuck" / "it won't load":** ask what the printer screen shows (any error code) before treating it as a hardware fault. The AMS pushing filament forward and then pulling it back after you insert a spool is normal preloading.
- **A slot shows "?" after inserting a spool:** filament in the toolhead blocks RFID reading. Unload, then Re-Read. More in `references/printer-ams-gotchas.md`.
- **Numbers, plate or mapping don't match what was approved:** stop and report. Don't send and explain afterwards.

## Reference files

- `references/job-prep.md`: read while doing step 2 (file provenance, what to check in an author's 3MF, Adapt Settings, filament dialogs, plates, skirts, plate type).
- `references/spools-and-purge.md`: read before choosing a slot, loading a new spool or refill, or when the nozzle holds a darker filament (oldest-first procedure, full AMS, refills, Auto Refill rules, remaining-weight accuracy, purge methods and what each achieved).
- `references/printer-ams-gotchas.md`: read when the printer or AMS behaves unexpectedly, or before relying on an AMS feature (P2S + AMS 2 Pro observations, mostly applicable to other models).
- `references/studio-macos.md`: read before operating Bambu Studio on macOS with computer use (opening files into the running instance, background vs full-screen controls, plate selection, camera, window restore).
- `references/cli-verify.md`: read if you want slicer numbers without the GUI (preset flattening, author overlays, filament per slot, reading results, known false successes, simulating Silent).
- `references/print-log.md`: read before writing the log entry if the project has no format of its own.

Scripts (read-only on their inputs; they write only the output path or work folder you give them; run the Python ones with `python3 -I`, `cli_slice.sh` with `sh`):

- `scripts/inspect_3mf.py`: summarize a 3MF (plates, placed and own sizes, scale, filaments, paint and effective filament, author's changes).
- `scripts/strip_paint.py`: copy a 3MF without color painting, for one-color prints.
- `scripts/flatten_preset.py`, `scripts/overlay_author_diffs.py`, `scripts/set_preset_keys.py`, `scripts/set_bed_type.py`, `scripts/cli_slice.sh`, `scripts/slice_report.py`: the CLI verification path in `references/cli-verify.md`.
- `scripts/presend_check.py`: read a sliced job's first layer before sending (pattern, plate-face area, distance to the plate edge, supports, skirt or brim on the plate, author's plate-face changes still in effect); prints a short block for the pre-send message, exit code 2 on a ⚠. Takes a G-code file or Studio's exported `.gcode.3mf`. See step 3.
- `scripts/preslice.py` (with `scripts/scale_preset.py` for its Silent simulation): that whole path in one command and one short report (time, grams, layers, height, filament changes, support, warnings; optional preset comparison); start here, see "One command" in `references/cli-verify.md`. Works on a copy in a temp folder it removes, or in `--workdir`.
