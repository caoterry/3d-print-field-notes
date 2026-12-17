# Bambu Studio on macOS with computer use

**Scope:** Bambu Studio 2.9.x on macOS, driving a P2S, with a computer-use toolset that offers both background (app-scoped) actions and full-screen control. Windows and Linux open files differently (Windows registers a `bambustudio://` scheme; macOS only `bambustudioopen:`), and none of this was tested there. The general idea carries over: load the file into the instance you already control, act in the background, and borrow the screen briefly for the few controls that need it.

## Opening a 3MF in the running instance

**Problem.** With the preference "Keep only one Bambu Studio instance" off (the default), Studio's macOS open-file handler starts a *new* process for any file whose name ends in lowercase `.3mf`. That check is case-sensitive (from Studio's source). Background tools only see the first instance's windows, so everything after that would need full-screen control, and you leave an extra instance behind.

**What worked (observed several times):**

```sh
cp "original.3mf" "/durable/notes/JOBNAME.3MF"   # uppercase extension
open -g -a BambuStudio "/durable/notes/JOBNAME.3MF"
```

- `-g` keeps Studio in the background.
- The file loads into the running instance as a project: same process, the window title changes, no file dialog, no "save the old project?" prompt.
- Whatever project was open is replaced. Make sure it isn't another session's unsent job: read the Studio window title (the project name) with a background screenshot; if it isn't a job you know was sent or abandoned, ask before replacing it.
- **Alternative:** turn on "Keep only one Bambu Studio instance" in Preferences, then `open -g -a BambuStudio file.3mf`. That's a settings change: ask the user first.
- If you did open a second instance (lowercase name, `open -b`, double-click), close it when you're done.
- If the user opens a model with MakerWorld's "Open in Bambu Studio" link, it arrives through a `bambustudioopen://` URL and a browser confirmation; asking them to download the file instead lets you open a copy and keep the original.

## Which controls work in the background

| Worked with background (app-scoped) actions | Needed full-screen control |
|---|---|
| Main tabs (Prepare, Preview, Device) | **Sync Printer Information** dialog (Adapt Settings), which belongs to another process |
| Plate thumbnails in Preview's left column (selecting one starts slicing) | **Filament dropdowns** (choosing the AMS filament) |
| Slice plate, Print plate | **Device page AMS controls:** slot select, Load / Unload, Re-Read, the gear, Auto Refill |
| Camera play button on the Device page | **Device page speed control** (the popup won't open) |
| Number-field up/down arrows on process pages | **Send** in the "Send print job" dialog (reported as another process) |
| Menus (File > New Project, File > Import...) | File dialogs (navigating to a folder) |
| Reading everything via background screenshots | Not yet tried in the background, so budget as full-screen: the process preset dropdown, the plate type selector, typing a value into a field |

**None of the right-hand column is needed** when the project was built for this printer and filament (`python3 -m printgate project`) and the owner clicks Send. Confirmed on 2026-12-17: such a project opened with no dialog, kept its changed settings, sliced, and went as far as Print plate in the background.

Typical full-screen budget otherwise: about 1.5–2 minutes when the Sync dialog appears (Adapt Settings, filament, slice, Print plate, Send), under 1 minute when the project is already adapted and only Send is needed, about 8 minutes for a manual purge plus AMS work. Tell the user the estimate when you ask.

## Reading the sliced file without exporting it

After Slice plate, Studio keeps the plate's G-code in its temp folder, so no export and no file dialog is needed:

```sh
ls -t "$(getconf DARWIN_USER_TEMP_DIR)"bamboo_model/*/*/Metadata/.*.gcode | head -1
```

"No matches found" means nothing is sliced in the open project. Copy the newest one, check that its time matches the slice you just made, and run the checks on the copy. Seen with Studio 2.9 on macOS.

## Doing a full-screen stretch

1. Ask the user, saying what you'll click and for how long.
2. Release any background control of Studio first; otherwise full-screen actions fail with "currently controlling ... in the background".
3. Studio has to be frontmost and on the current Space. Otherwise background scrolling does nothing and full-screen clicks fail with "Could not verify which document this window is editing".
4. Do all the full-screen steps in one go, then release immediately. For Send, release as soon as the upload starts and confirm success in the background.
5. **The Sync dialog can open behind the main window.** Pressing Return didn't dismiss it. What worked: drag the main window aside, click Adapt Settings, then use Window > Center to put the main window back. Position was close to the original, not exact; tell the user if you moved something.
6. Don't touch unrelated floating windows (an old speed-mode popup, for example).

## Keeping screenshots cheap

Screenshots stay in the conversation and are the largest context cost of a send. Measured on one send (2026-12-13, P2S, file needed Adapt Settings): 31 screenshots, about 45k tokens, more than every other part of the send together. A 1200×800 window frame is about 1,300 tokens, a full-screen frame about 1,650; cost scales with pixel count.

Take the same checks with fewer pixels:

- **Looking** (which tab is open, did the dialog appear, is the job listed, is the plate empty): `scale: 0.4`, about a sixth of the cost. Layout, thumbnails and large labels are readable at that size; small text is not.
- **Reading** (time, grams, layers, preset name, slot letters, anything in the send dialog): `zoom` on just that region. Never read a number or a preset name from a scaled-down frame.
- **One look per batch.** Chain the predictable steps (choose filament, delete the unused slot, open Others, set Skirt loops, open Strength, Slice plate) in a single batch, with a zoom on each field that has to be verified, and one frame at the end. Not one screenshot after every click.
- Small dialogs (Sync Printer Information, Send print job) are separate windows: capture the dialog's own window instead of the whole screen.

What must still be seen is unchanged: empty plate in the live camera, AMS slot by slot, the preset Adapt Settings landed on, the author's changes still flagged (except plate-face ones you set back to default, SKILL.md step 2.4), the `presend_check.py` block, the slice numbers, and every field of the send dialog.

Target for a send that includes Adapt Settings: about 12 images and under 20k tokens (a target set on 2026-12-14, not yet measured on a real send; record the actual count in the log entry the first time).

## Selecting a plate (multi-plate files)

- In the background, clicking a plate's row in the Prepare tab's Objects list, or clicking the plate in the 3D view, did **not** change the current plate (it did with full-screen control). Use the **Preview** tab: click the plate's thumbnail in the left column, and Studio slices that plate.
- Confirm the plate by the send dialog's title and thumbnail.
- **Don't use the search box above the Objects list.** In Studio 2.9.x, searching and then hovering over the results froze the main thread (100% CPU) and Studio had to be force-quit. On relaunch, Restore brought the adapted project back.
- A freshly opened multi-plate project shows all plates zoomed out, several per row; with full-screen control, clicking one darkens it to show it's selected.

## Camera

The Device page shows a stale "Non-live image" first. Click play (works in the background), wait 10–15 seconds, then take a background screenshot. Check that the plate is empty. Thin strings or a faint outline left on the plate are worth mentioning; a part or blob is a stop.

## Keyboard shortcuts (from Studio's source)

- ⌘R: Slice plate
- ⌘⇧G: Print plate (opens the send dialog)
- ⌘G: Export plate sliced file

There's no shortcut for Send or for Slice all.

## Sending without the Mac at all

For a MakerWorld model whose profile lists the user's printer, the user can tap Print in Bambu Handy. MakerWorld's one-step printing re-slices in the cloud for the chosen printer and filament and keeps the profile's key settings. It uses no screen, but you can't change settings or see the sliced result, and you won't know it started unless the user tells you. Give them the profile name, plate type and slot.

## Other things that cost time once

- The Bambu CLI writes `result.json` into the current directory, even for `--help`. Always `cd` into a scratch folder before running it.
- A CLI run without `TMPDIR` pointing at scratch can leave a project backup in the system temp folder.
- The Device page's remaining-filament bar is hard to read on dark spools; use Handy's spool page for grams.
