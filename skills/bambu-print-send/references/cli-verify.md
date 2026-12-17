# Verifying slicer numbers with the Bambu Studio CLI

Optional. Use it to get time, grams and warnings before asking the user to approve, to compare settings variants, or to check Studio's numbers. **Never send a CLI-sliced file to the printer.** Every real send was sliced in the GUI. The CLI output also differs in metadata (an empty `printer_model_id`, a few config keys missing), and nobody has printed one.

Tested with Bambu Studio 2.9.x on macOS (the binary is `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`). On other systems, point `BAMBU_STUDIO_BIN` at the executable.

## One command

`scripts/preslice.py` runs every step of the manual path below on a private copy of the 3MF and prints one short report. Start with it whenever you want numbers: before asking for approval, for a relay or repeat without numbers, to compare presets, to estimate Silent. One call, 5–30 s on the functional parts tried so far; nothing lands in the current folder.

```sh
S=/path/to/skill/scripts
# The file's own preset family on the P2S, in PETG, textured plate, 10 skirt loops for a purge:
python3 -I $S/preslice.py model.3mf --filament "Bambu PETG Basic" --bed "Textured PEI Plate" --skirt 10
# A named preset against an alternative, with Silent estimates for both:
python3 -I $S/preslice.py model.3mf --process "0.20mm Standard" --filament "Bambu PETG Basic" \
    --bed "Textured PEI Plate" --skirt 10 --compare "0.16mm Standard" --silent-sim
```

Preset names can be the full name or the part before ` @`; they are resolved for `--printer` (default `Bambu Lab P2S 0.4 nozzle`), and a wrong name fails, usually with the valid ones listed. Without `--process` it takes the file's own family. Also: `--set key=value` (process settings, repeatable), `--slots auto|all|N,N`, `--no-author-diffs`, `--plate N`, `--workdir DIR` (keeps presets, logs and G-code), `--json`.

Reading the report, top to bottom: file and SHA-256; objects with W × D × H and scale (compare with the approved size); the printer, process and filament the G-code was really sliced with, next to the file's own; which slot prints and why (`auto` follows the object's slot and its paint); plate type; every override (the author's changes as key=value, then `--skirt`/`--set`); notes; then per process one line `time | grams | layers | height | filament changes | support | warnings`, and with `--silent-sim` a second line: speeds ×0.5, then speeds and accelerations ×0.5 (quote the second as the Silent estimate). `PRESLICE OK` means the checks passed: real printer G-code (flattened presets), every used slot sliced with the requested filament, every override present in the G-code header, input file unchanged. `PRESLICE FAILED: reason` (exit 1) means there are no numbers to quote; the false successes described below are failures here.

Use the manual path below when: slots need different filament presets (the wrapper loads one preset into every slot); a filament or printer setting must change; the paint has to go first (`strip_paint.py`, then preslice the copy); the file is not a Bambu project 3MF; or it fails on supports in a 3MF saved by Studio 1.x (the CLI converts them: take those numbers from the GUI). Identical runs can differ by a second, once by 11 s on a 4-hour job: the slicer is not fully deterministic, so don't chase seconds.

## The trap: exit code 0 with broken G-code

The system presets in `.../Resources/profiles/BBL/{machine,process,filament}/` build on each other through `inherits` and `include`. The CLI doesn't resolve those chains (it expects pre-flattened `machine_full/` and `process_full/` folders that the desktop app doesn't ship). Feed it a raw preset and it still exits 0 with "Success", but the G-code has a generic `G28` start sequence, `printer_structure = i3` and no filament-change code. **That file must never be printed.** `slice_report.py` flags this.

`--switch-process` (meant to keep the author's changes when changing printer) fails for the same reason ("no_system_process"). The overlay script below does that job instead.

## Steps

All paths below are placeholders. Work in a scratch folder, never in the project or download folder.

```sh
BBL=/Applications/BambuStudio.app/Contents/Resources/profiles/BBL
W=/path/to/scratch/run1            # one folder per run
S=/path/to/skill/scripts

# 1. Flatten the presets you need (once per printer, process, filament)
mkdir -p presets
python3 -I $S/flatten_preset.py "$BBL" machine  "Bambu Lab P2S 0.4 nozzle"  presets/machine.json
python3 -I $S/flatten_preset.py "$BBL" process  "0.20mm Standard @BBL P2S"  presets/process.json
python3 -I $S/flatten_preset.py "$BBL" filament "Bambu PLA Basic @BBL P2S"  presets/pla_basic.json

# 2. Lay the author's process changes on top (reads different_settings_to_system[0] from the 3MF)
python3 -I $S/overlay_author_diffs.py model.3mf presets/process.json presets/process_author.json

# 3. Any changes the user approved (skirt for purging, a support gap...)
python3 -I $S/set_preset_keys.py presets/process_author.json presets/process_job.json skirt_loops=10

# 4. If the 3MF names a different plate type, make a CLI-only copy with the right one
python3 -I $S/set_bed_type.py model.3mf model_bed.3mf "Textured PEI Plate"

# 5. Slice one plate. FILAMENTS needs one entry per filament slot in the project, joined with ';'
sh $S/cli_slice.sh "$W" presets/machine.json presets/process_job.json \
   "presets/pla_basic.json" model_bed.3mf 1

# 6. Read the result
python3 -I $S/slice_report.py "$W/out"
```

Use the process preset that Adapt Settings will land on: normally the same layer-height family as the author's ("0.16mm High Quality @BBL A1M" → "0.16mm High Quality @BBL P2S"), or the one the user approved. Confirm it in the GUI before sending. Preset names differ by printer and filament: P2S filament presets include names like `Bambu PETG Basic @BBL P2S 0.4 nozzle`. List the folder to find the exact name. `flatten_preset.py` prints the inheritance chain it resolved; check it ends at the preset you meant.

## Things that went wrong once

- **Filament per slot.** A project with 6 filament slots needs 6 entries in `--load-filaments` (`cli_slice.sh` now repeats a single preset for every slot and refuses any other count that doesn't match). Only giving the first one left the other five on the project's own filament: a tray painted entirely to slot 6 was sliced as PLA instead of PETG. `inspect_3mf.py` shows which slots are used.
- **Support type.** One CLI run's header said `normal(auto)` where the GUI used `tree(auto)`; support grams differed (2.9 g against 0.6 g). When numbers disagree, trust the GUI and look at the support settings.
- **Author's filament changes aren't applied** by the overlay script (it only does the process entry). That matches choosing Discard in the GUI.
- **Simulating Silent:** adding `M220 S50` to the start G-code does nothing (the slicer ignores it). Instead, halve the speed and acceleration values in the process preset with `set_preset_keys.py` (Bambu's speed-mode table gives 50% for both in Silent) and slice again: that slice's time is the realistic Silent estimate. Worth it for a long flat or functional part, where the 1.35–2× rule of thumb is wide.
- **"Invalid T command (T65535)"** in the log is harmless.

## How close CLI and GUI get

When presets, author changes, filament and plate match, CLI and GUI agreed to the minute and to 0.01 g on several jobs (for example 2 h 25 min / 112.39 g in both, and 15 h 47 min vs 15 h 48 min on a 15-hour job). A bigger gap means a setting differs: find it before sending.

## Housekeeping

- Always pass `--datadir` (an empty folder in scratch), `--outputdir`, and set `TMPDIR` to scratch; `cli_slice.sh` does this. It also `cd`s into the run folder, because the CLI writes `result.json` into the current directory.
- Keep flattened presets in scratch; they're cheap to regenerate.
