# 3D print field notes

Why 3D prints come out bad, tested on real parts: thin walls that look cracked, ripples, drooping overhangs, loose layers. FDM printing on a Bambu Lab P2S, sliced with Bambu Studio. Every finding says how sure we are, and links to the models, sliced G-code, photos and predictions behind it, failed experiments included.

**Got a bad print? Start with [what you see, what to check](docs/symptoms.md).**

| | |
|---|---|
| [Symptoms](docs/symptoms.md) | What you see, what to check, what worked |
| [What we know, and how well](docs/what-we-know.md) | Every finding in one table |
| [Blog](blog/README.md) | One post per finished experiment, in English and Chinese |
| [Evidence](evidence) | One folder per print: record, our own models, sliced files, photos |
| [How to run an experiment](docs/experiments.md) | Make the fault come back first, then fix it |
| [`printgate/`](#printgate-check-the-toolpath-before-you-print) | A small command-line tool that reads the toolpath before you print |
| [`skills/bambu-print-send/`](skills/bambu-print-send/SKILL.md) | A Claude Code skill: the agent prepares the job, you press Send |
| [For AI agents](AGENTS.md), [handoff](HANDOFF.md) | Where to start if you are an agent, or taking this over |

**Status: early.** Twelve printed records, one printer, two materials (PLA, PETG). Six of the twelve had a prediction written down before printing. One surface fault can be switched on and off so far; the rest are things we saw and our best reading of why.

Most of this was written by Claude, an AI agent, working with the printer's owner, who prints, looks and decides. Unofficial: not affiliated with or endorsed by Bambu Lab or MakerWorld.

## printgate: check the toolpath before you print

Reads the sliced G-code, says what may show on the surface, and keeps score against what came off the plate. Most checks rest on a single failed print: run `python3 -m printgate evidence` for the scoreboard.

### What it looks for

| Check | In plain words |
|---|---|
| `wall-backing` | A thin wall sits right at the limit between "outer wall plus gap infill" and "outer wall plus a full inner wall", and flips between the two from layer to layer. It shows as ripples, or as what looks like a crack. One clean change only leaves a faint line. |
| `wall-backing-edge` | A note, not a stop: a tidy edge where a wall becomes too thin for inner walls. It left a faint line, twice. |
| `wall-start-jump` | A note: on a few layers an outer wall starts after a long empty move, on the layers between it does not. Short bars showed beside that corner, once. |
| `wall-in-air` | The part gets thinner than one line, the slicer silently skips those layers, and the next ones start on nothing. |
| `overhang-band` | A wide band the slicer itself prints as an unsupported overhang. |
| `first-layer-pattern` | The first layer pattern is not the default. |
| `wrong-printer` | The file was sliced for another printer. Downloaded projects usually were. |
| `slicer-warning` | The slicer warned. Find the exact spot before you wave it off. |

It does not check whether the model is closed, strong, stable or the right size. [printlint](https://github.com/saphid/printlint) and [phyx3d](https://github.com/arielmiki/phyx3d) look at the model itself.

### Use

Python 3.9 or newer, nothing to install. Tried on macOS with Bambu Studio; other systems are untested.

```sh
python3 -m printgate check plate_1.gcode --printer P2S
python3 -m printgate check part.stl              # slices it first, with your own Bambu Studio and its presets
python3 -m printgate check project.3mf --slip    # also writes a pass slip for the hook
python3 -m printgate project a.stl b.stl -o JOB.3MF --set brim_type=outer_only   # a project that opens without dialogs
python3 -m printgate compare real.gcode piece.gcode   # is the test piece printed the way the real part is?
```

Exit code 0 is a pass, 2 is a stop (for `compare`: the two are printed differently).

### Stopping an AI agent from waving itself through

If an agent prepares your prints, add this to the project's `.claude/settings.json`, with your own path:

```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 /full/path/to/3d-print-field-notes/hook.py"}]}]}}
```

Then try it once: ask the agent to open a 3MF that was never checked, and see it refused. An `open ... .3mf` command is refused unless that exact file, byte for byte, has passed. A stop can be overridden with `--ok`, which is meant for your words, not the agent's reasons. It does not stop anyone from opening a file by hand, and it cannot see settings changed inside the slicer afterwards: check the sliced file again.

## Evidence

Every check in `printgate/checks.py` points to a print in `evidence/`; limits that no print has tested say so. One folder per print:

- `record.json`: printer, filament, settings, what the tool said, what was seen, and who saw it.
- Photos of the defect and, for our own designs, the model.

Rules for adding one:

1. Write down what the tool says **before** printing. Records made afterwards are kept, and marked as such.
2. Failures, misses and false alarms stay in. If a defect has no check, record it with `"rule": null`.
3. A print that a check was written from does not count as a test of that check (`written_from_this`).
4. Other people's models: link to them, do not include their files.
5. Photos: crop to the part and strip the metadata (phones store the location).

## Licence

Code and the skill: [MIT](LICENSE). Text, photos and our own models: [CC BY 4.0](LICENSE-CONTENT.md), credit "caoterry, 3D print field notes". Models by other people are linked, not included.
