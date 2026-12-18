# What we know, and how well

One printer (Bambu Lab P2S, 0.4 mm nozzle), PLA Basic and PETG Basic, 0.20 mm Standard unless noted. Last updated 2026-12-17.

How sure:
- **On/off**: one thing was changed and the fault went away.
- **Seen**: it happened on a real print. The cause is our best reading, not proven.
- **Read**: from other people's sources, not tried here.

One surface fault is in the first group so far, the crack-like patch, and one fit problem.

## Surfaces

| What | How sure | Where |
|---|---|---|
| A rounded edge that touches the plate starts almost flat, and its first 4 mm droop. Use a straight slope instead. | Seen, with tree support under both ends | `2026-12-11-purge-bucket-v1` |
| Right at the plate and without support, a slope of 25 degrees from horizontal came out jagged. On the 35 degree one the owner pointed out only the band described below. | Seen, on a 6 mm high piece | `2026-12-13-foot-test` |
| Flat teeth of 20 to 36 degrees differed less than expected: 20 and 24 were the worst, uneven but without strings. So the slope alone does not decide it. | Seen | `2026-12-14-angle-comb` |
| Faces that lean inward (inside of a bowl) string where faces that lean outward at the same angle are fine. | Seen once | `2026-12-12-overhang-plate-a` |
| A 4 mm floor left a visible band where it closed over its infill; a 2 mm floor did not. | Seen once | `2026-12-13-foot-test` |
| Thin walls: places where the wall was made locally thicker showed as ripples on the outside. Keep a thin wall the same thickness on every layer, measured horizontally. 1.6 mm gives four full lines and no gap fill. | Ripples seen. The cure: one small upright 1.6 mm panel was clean (`wall-steps`), and the whole bucket reprinted without local thickening had none. Seen on the real part, once | `2026-12-17-purge-bucket-v2`, `2026-12-17-purge-bucket-v3` |
| One clean change from gap fill to a full inner wall leaves only a faint line. | Seen twice: on small upright panels sliced slower than the bucket (143 against 200 mm/s), and on the bucket itself at full speed, where the line ended in a small slit at the rim | `wall-steps`, `2026-12-17-purge-bucket-v3` |
| A crack-like patch on a thin sloped wall went away when every layer was made 1.6 mm thick, with nothing else changed. | **On/off** on a piece cut from the part; then seen on the whole part, once | `bucket-corner-pair`, `2026-12-17-purge-bucket-v3` |
| Why: where the inner wall ends at a slightly different place on every layer, it looks like a crack. Where the end moves tidily, it leaves a faint line. | Seen, both kinds on one piece; the heights match. Not proven separately | `bucket-corner-pair` |
| Short bars beside a corner, a few layers each: on those layers the outer wall started after a 158 mm empty move, on the layers between it started right after the inner wall. Three groups in the file, three bars on the part, same spacing within 0.3 mm. Moves of 46 mm elsewhere on the part left nothing we can see. | Seen once. Why such a start looks different is a guess | `2026-12-17-purge-bucket-v3` |
| A model we called "1.6 mm everywhere" was 1.0 to 1.45 mm beside two corners. Measure the model, or read the sliced file for gap fill and say where it is. | Seen | `2026-12-17-purge-bucket-v3` |
| A neck thinner than one line is silently left out of the sliced file: 0.285 mm vanished for three layers, and what was above it came loose. The slicer's warning was about another spot. | Seen | `2026-12-17-purge-bucket-v2` |
| A profile author's concentric first layer tore on a 246 mm wide panel. Put settings that shape the plate face back to the default. | Seen once | `2026-12-15-litter-box-gate` |
| Unsupported bridges inside a part can leave a tangle underneath. The checks here do not count bridges. | Seen once | `2026-12-14-drying-rack` |
| A solid floor shrinks and pulls thin walls in, up to the top of the floor. | Read: Bambu forum, [46073](https://forum.bambulab.com/t/bottom-layer-is-smaller-than-the-walls/46073), [48017](https://forum.bambulab.com/t/base-layers-wall-constricts-or-pulls-in/48017) | may explain the comb; the 2 mm floor on the foot test left no band, so it is not the whole story |
| A sudden change in layer time leaves a line around the whole part. | Read: [Prusa](https://help.prusa3d.com/en/article/the-benchy-hull-line_124745/) | |
| Established overhang tests compare each face with a 45 degree face on the same piece, in coarse steps, part in hand. None reads a pass angle off one photo. | Read: [Kickstarter x Autodesk](https://github.com/kickstarter/kickstarter-autodesk-3d) | why the comb was a poor test |

## Fit

| What | How sure | Where |
|---|---|---|
| A wobble blamed on the bucket came from its hook: a tapered seat copied as a flat post stood 1.5 mm proud. With the taper restored, the owner calls it steadier to mount and steadier once hung. | On/off, better rather than cured (the same bucket, only the hook changed); by feel, not measured | `2026-12-17-hook-v3` |
| Print a mating part alone first. That hook took 0.2 g and 9 minutes; finding out on the full print took 81 g. | | |

## Slicing and speed

| What | How sure |
|---|---|
| Presets differ in more than layer height. P2S outer walls run at 200 mm/s in 0.20 Standard and 60 mm/s in the 0.12 and 0.08 High Quality presets. Changing the preset changes two things at once. | Read from the presets of Bambu Studio 2.9 |
| A small part is slowed down automatically when its layers are too short to cool. | Measured in sliced files, `wall-steps` |
| Silent mode halves speed and acceleration. Prints take about 1.3 to 1.6 times as long, not 2 times, because detailed parts rarely reach full speed. | Simulated for six jobs; the finish time of one real print fitted |
| A downloaded project carries its author's printer. Check it again after switching it to yours. | Seen |
| A project that changes a setting must list it in `different_settings_to_system`, or Bambu Studio may reset it when the project is opened. `printgate project` writes the list, and the changes survived opening. Leaving the list out was not tried. | Half tested, 2026-12-17 |

## Working with an agent

From the owner's complaints and our own log, not from measurements.

- Written lessons did not stop repeat mistakes; a check that runs before every print, and refuses, did more. New lessons go into a check first, into text second.
- Four untried changes went into one long print. Now: anything untried that takes more than an hour gets tried small first.
- The agent called a result "certain" from a different shape. Say what a claim rests on, and whether this shape has ever been printed.
- A check that is tuned on a failed print and then "finds" that print has not been tested.

## Not known

- Whether the Arachne wall generator avoids the crack-like patch. All our parts used Classic.
- Whether even walls also cure the ripples at thickened rims (the new bucket will show), and whether the slope of the face matters.
- Why teeth of 20 to 36 degrees are sunken over the lowest 2 mm.
- Anything on other printers, nozzles, materials or slicers.
- How bad a flaw will look. Location has been predictable; severity has not.
