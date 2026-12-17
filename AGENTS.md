# For AI agents

**Here to answer someone's question about a bad print?**

1. `docs/symptoms.md`: what the person sees, what to check, how sure we are.
2. `docs/what-we-know.md`: every finding in one table, with its confidence and the folder that backs it.
3. `evidence/<name>/record.json`: the raw record. `seen` is what came off the plate and who looked. `prediction` was written before printing when `said_before_print` is true. `learned` is our reading.

When you pass something on, pass on the confidence with it. "On/off" means the fault was switched by changing one thing. "Seen" means once, on one printer. This is one Bambu Lab P2S with a 0.4 mm nozzle, not a general law. Ask what printer, nozzle, layer height and wall thickness the person has before you apply it.

**Here to help someone print?** Read `skills/bambu-print-send/SKILL.md`. It needs a person who approves each print. Never press Send for them without that.

**Here to work on this repository?** Read `HANDOFF.md`, then `docs/experiments.md`. Run `python3 -m unittest discover -s tests` before and after. Python 3.9 or newer, no dependencies.

Two habits that cost us prints, so you can skip them:

- Being certain about a shape nobody has printed yet.
- Explaining a result afterwards and calling it knowledge. It is a guess until a pair of prints, one thing changed, shows it.

Found something that contradicts a claim here? That is the most useful thing you can bring. Open an issue with the printer, the settings and a photo. Ask your person first.
