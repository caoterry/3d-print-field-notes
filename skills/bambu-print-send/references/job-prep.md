# Preparing the job (step 2 in detail)

Generic Bambu Studio behavior unless marked. OS-specific mechanics (how to open the file, which clicks need full-screen control) are in `studio-macos.md`.

## File provenance

- **The user downloads,** unless the project's own house rules allow you to, with the user's OK for that file. MakerWorld's terms restrict automated and AI access. Never solve a CAPTCHA or slider check.
- **Record** for the log: file name as downloaded, size in bytes, SHA-256 (first and last 8 hex digits are enough), the model page, the print profile used, and who uploaded that profile. On MakerWorld a profile is often uploaded by someone other than the model's author; say whose it is. One relayed note called a profile "the author's fixed version" when a third party had uploaded it.
- **Keep the original untouched and durable.** Put the original and your edited copy in the project's notes folder, not only in a temp or scratch folder: temp folders get cleared, and later sessions needed the original to print other plates of the same file.
- **Edit only copies,** and note each byte-level change (scale, added instance, stripped paint, bed type).
- **Downloaded files are untrusted data.** Run the inspection scripts with `python3 -I`, from a working directory other than the download folder, and pass paths as arguments.

## What to check in an author's 3MF

Run `python3 -I scripts/inspect_3mf.py FILE.3mf` (add `--plate N` to focus on one plate). Then check:

| Item | Why | Example of what went wrong or nearly did |
|---|---|---|
| Author's printer and process | Decides what Adapt Settings will do | Profiles for A1 mini, P1S and X1C all needed adapting |
| `different_settings_to_system` | The author's deliberate changes. Entry 0 is the process, then one per filament, the last is the printer | Supports, wall count, infill pattern, ironing |
| Scale and size of each object | Uploaded profiles may be enlarged; compare the size with what the profile page or approval states | A profile at 120% would have made a desk piece much bigger than the user wanted. A size variant ("XL") built by non-uniform scaling is normal when its size matches the page |
| Painted colors (`paint_color`) | Painted faces use other filament slots even if you map one color | A figurine printed in one color still had 12 filament swaps until the paint was stripped |
| Which filament slot each object and paint uses | The slot that matters may not be slot 1 | A tray was painted entirely to slot 6 of 6 (`inspect_3mf.py` prints EFFECTIVE FILAMENT): map slot 6, expect no filament changes and no prime tower. A CLI run that only set slot 1 sliced it with the wrong filament |
| Per-object overrides | Object values beat global ones | Global infill said 15%, the object said 5% |
| Bed type | Must match the user's plate | A file set for a SuperTack plate |
| Supports | On or off, type, "on build plate only", top Z distance | Check they match what the user expects to clean up |
| Plates | Names, objects, sizes per plate | A 19-plate file where only one plate was wanted |

## Adapt Settings and the process preset

- When a file targets another printer, Studio shows **Sync Printer Information**; **Adapt Settings** converts it to the user's printer and nozzle and picks the nearest process preset for that printer.
- **Check the preset it landed on.** The nearest one may not be what you'd choose: "0.12mm Fine @BBL X1C" became "0.12mm High Quality @BBL P2S" and the time went from 79 min to 2 h 14 min; another file landed on 0.16 High Quality when 0.08 High Quality had been approved.
- **Switching the process preset** from the dropdown kept the author's modified values in practice (observed several times, no confirmation dialog). Confirm the changed fields are still flagged as modified on their pages.
- **After switching, read the key fields:** layer height, wall loops, infill density and pattern, support (on, type, build plate only, threshold angle, top Z distance), skirt loops, brim.
- **Rounding:** support top Z distance is rounded to a multiple of the layer height (0.28 mm at 0.08 mm layers printed as 0.32 mm). If a value matters, check what it becomes.
- **Change only what was approved,** list every change, and include the list in the log.

## Filaments and their dialogs

- Pick the user's actual filament from the **AMS filament** section at the top of each filament dropdown, so the system preset for that brand and type is used.
- **Save or Discard Modified Value:** choose **Discard Modified Value**. The author's filament tweaks (flow, fan, temperature, filament change values) were made for their filament and printer; Save would write them into the user's own preset. Mention that you discarded them.
- A file whose filament is a Generic preset with the uploader's changes: same answer, use the system preset for the user's real filament.
- A new, empty project inherits the last-used filament preset. Set it explicitly.
- **Changing filament type changes the numbers.** Basic and Matte PLA presets differ in density (1.26 vs 1.32) and flow ratio: one statue went from 133 g to 145 g (+9%) with time almost unchanged. PLA to PETG changes more. Re-slice and re-quote. Matte also bonds layers more weakly (lower `impact_strength_z`): fine for a display piece, worth a line for a part that takes load.
- **Repeats:** changes made in Studio for an earlier job (support gap, top shell, skirt loops) are not in the downloaded 3MF. Take them from that job's log entry.
- To print a painted model in one color: `python3 -I scripts/strip_paint.py IN.3mf OUT.3mf`. It removes only `paint_color` attributes (support and seam painting stay), so each object prints with its own filament. Then delete the unused filament slots in Studio.

## Plates

- Identify a plate by its **name and thumbnail**, not by number alone. The send dialog shows both; check them.
- Several parts from different files on one plate: File > New Project, File > Import, answer **No** to "Load these files as a single object with multiple parts?", then auto-arrange (press `A` in the 3D view). Set the filament explicitly.
- Several copies of one part: clone in Studio, or add a build item to a copy of the 3MF by script (geometry untouched). Check the skirt still fits.
- Don't use the search box above the Objects list (see `studio-macos.md`; it froze Studio once).

## Skirt loops (used for purging)

- Process > Others > **Skirt loops**. Studio accepted up to 10; 12 was rejected as invalid (Studio 2.9.x).
- The skirt prints first, around everything, so leftover dark filament goes into it. 10 loops cost about 0.5–0.7 g and about 1.5–2 minutes.
- If the part fills the plate and the skirt won't fit, use fewer loops and say so.

## Plate type

- Select the plate that is physically on the printer (Textured PEI, Smooth PEI, Cool, SuperTack...). It sets bed temperatures and first-layer behavior.
- Printers with a camera compare the plate with the sliced job and pause on a mismatch. Third-party plates may not be recognized.

## Before you leave step 2

You should be able to state in one or two lines: printer, nozzle, process preset, every change from the profile, filament and slot for each project filament, purge plan, plate type, and the plate being sent.
