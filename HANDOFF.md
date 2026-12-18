# Handoff: start here

For the next person or agent who takes this over with no other context. Written 2026-12-17.

## What this is

Everything learned from one home printer about predicting what a print will look like, in five parts:

| Part | What it gives you |
|---|---|
| `skills/bambu-print-send/` | The procedure for getting a job onto a Bambu Lab printer. An agent prepares everything in the background, the owner checks one window and presses Send. Start with "The quickest way to run this" in `SKILL.md`. |
| `printgate/` | The tool: check a sliced file, build a ready project, compare a test piece with the real part, keep score. |
| `evidence/` | Every experiment, including the failed and useless ones, with models and photos where they are ours. |
| `blog/` | The same story for readers: one post per finished experiment. Rules in [blog/README.md](blog/README.md). |
| `docs/` | [Symptoms](docs/symptoms.md), [what we know, and how well](docs/what-we-know.md), [how to run an experiment](docs/experiments.md), and a [template for your own house rules](docs/house-rules.example.md). |

## First hour

1. Read `docs/what-we-know.md`, then `docs/experiments.md`. Ten minutes.
2. From this folder: `python3 -m unittest discover -s tests` and `python3 -m printgate evidence`.
3. Slice something: `python3 -m printgate check evidence/2026-12-17-hook-v3/hook-v3.stl` (needs Bambu Studio installed; nothing is printed).
4. Copy `docs/house-rules.example.md` into your own project and fill it in. The skill reads your values from there; none are stored here.
5. To use the skill in Claude Code: `ln -s "$PWD/skills/bambu-print-send" ~/.claude/skills/bambu-print-send`.

## Where things stand

- `evidence/bucket-corner-pair` is done: the cracked corner cracked again, the same corner with an even 1.6 mm wall came out clean. This is the one surface fault we can switch on and off.
- The whole bucket with even walls is printed: `evidence/2026-12-17-purge-bucket-v3`. No ripples, no crack. Two small flaws were left by the rear corners, and both were traced in the sliced file: a faint slanted line where the wall is thinner than we had said, and three short bars where the outer wall starts after a long empty move. Neither has been switched on and off. If the bucket is printed again, cut the rear corner out of this version and out of a corrected one and print them side by side.
- `wall-backing-edge` and `wall-start-jump` were written from that print. They are notes, and nothing has tested them yet.
- The checks are young. Most were written from a single failed print, so finding that print again is not a test; the scoreboard leaves those out.
- `compare` is new. It tells the `wall-steps` plate apart from the real bucket, which is the mistake it was written for. Its limits are first guesses.

## Not in here

- The parametric source of the bucket. The finished models are here as STL; the small test pieces have their OpenSCAD source.
- The second skill that `SKILL.md` mentions, `makerworld-model-scout`. Everything works without it.
- The owner's own house rules and print log.

## How to add to it

Anything new goes in as three things: a record in `evidence/`, one changed line in `docs/what-we-know.md` and `docs/symptoms.md` with how sure it is, and, when an experiment is finished, a post in `blog/`. If it should stop a bad print next time, it also becomes a check in `printgate/checks.py`, pointing at the record. Text alone did not prevent repeats.

## Limits to respect

- The owner says when to print, and what gets published. A question is not a yes.
- A stop in the check goes to the owner. `--ok` takes the owner's own words only.
- One printer, one nozzle size, two materials, macOS. Do not generalise beyond that without a print.
