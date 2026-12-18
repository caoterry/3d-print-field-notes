# 3D print surface problems: what you see, what to check

For FDM/FFF prints. Everything here was seen on our own prints: one Bambu Lab P2S, 0.4 mm nozzle, PLA Basic and PETG Basic, 0.20 mm layers, sliced with Bambu Studio. Other printers may differ.

**How sure** is the part to read first. "On/off" means we made the fault appear and disappear by changing one thing. "Seen" means it happened, and the cause is our best reading.

## A thin wall looks cracked, or has a rough ragged patch, but is not broken

- **Check:** does the wall thickness sit near the limit where the slicer switches between gap infill and a full inner wall? With a 0.4 mm nozzle and the 0.20 mm Standard preset that was about 1.4 to 1.5 mm. In the preview, color by line type and step through the layers: look for an inner wall that ends at a slightly different place on every layer.
- **What worked:** the same thickness on every layer, measured horizontally, at a whole number of lines. 1.6 mm gave four full lines.
- **How sure:** On/off, one pair of test pieces. [Evidence](../evidence/bucket-corner-pair), [post](../blog/2026-12-17-thin-wall-looks-cracked.md).
- **Not tried:** the Arachne wall generator, which varies line width. Ours was Classic.

## Ripples or waves on the outside of a thin wall, where the inside gets thicker

- **Check:** the same switch between gap infill and inner wall, around a thickened rim, rib or hole edge.
- **What to try:** do not thicken a thin wall locally. Make the whole wall thick enough.
- **How sure:** the ripples were seen. The cure is untested on a real part. [Evidence](../evidence/2026-12-17-purge-bucket-v2).

## One faint straight line on the outside of a wall

- **Check:** a single clean change in what is behind the outer wall: a floor that ends, a wall that gains one line.
- **Worth fixing?** The owner of ours did not mind it.
- **Also:** a slanted one beside a corner means the wall gets thinner towards that corner. Ours ended in a small slit at the rim.
- **How sure:** Seen twice: where we predicted it ([evidence](../evidence/wall-steps)), and where we had not looked ([evidence](../evidence/2026-12-17-purge-bucket-v3)). `python3 -m printgate check` lists such edges as `wall-backing-edge`.

## Short bars beside a corner, each a few layers thick

- **Check:** where the outer wall of that face starts on those layers. Ours started at that corner after a 158 mm empty move on 15 layers in three groups, and right after the inner wall on every other layer. `python3 -m printgate check` lists such groups as `wall-start-jump`.
- **What worked:** nothing tried yet. On our part the groups sit where a thin zone in the wall begins, so making the wall even there is the first thing we would try.
- **How sure:** Seen once. The places match; the reason the start looks different is a guess. [Evidence](../evidence/2026-12-17-purge-bucket-v3).

## A strip came loose near the top, and the slicer did not warn

- **Check:** step through the sliced layers there. A neck thinner than one line is left out of the file without a message, and the layers above start on nothing. Ours was 0.285 mm in the model and missing for three layers.
- **What to try:** no feature thinner than one line width (about 0.42 mm), or remove it.
- **How sure:** Seen. [Evidence](../evidence/2026-12-17-purge-bucket-v2).

## Drooping, rough first few millimetres on a rounded bottom edge

- **Check:** a rounded edge that touches the plate starts almost flat, so its first layers are an overhang.
- **What to try:** a straight slope at the plate. 25 degrees from horizontal came out jagged on our printer. At 35 the owner pointed out no droop.
- **How sure:** Seen, on a small piece. [Evidence](../evidence/2026-12-13-foot-test).

## A visible band a few millimetres above the plate

- **Check:** is it level with the top of a thick floor, where solid layers close over infill? Our 4 mm floor left a band at 3 to 4 mm. A 2 mm floor did not.
- **How sure:** Seen once. [Evidence](../evidence/2026-12-13-foot-test).

## The face on the plate is torn or wrinkled at the corners of a wide flat panel

- **Check:** the first-layer pattern. A downloaded profile had set it to concentric, on a 246 mm wide panel.
- **What to try:** set the bottom surface pattern back to the default.
- **How sure:** Seen once, on a downloaded model. The default pattern was never tried on the same panel. [Evidence](../evidence/2026-12-15-litter-box-gate).

## Strings across the inside of a bowl or hole, while the outside is fine at the same angle

- **Check:** faces that lean inward behaved worse than faces that lean outward at the same slope.
- **How sure:** Seen once. [Evidence](../evidence/2026-12-12-overhang-plate-a).

## A small test print comes out fine, the real part does not

- **Check:** compare the sliced speeds. A small piece finishes each layer too fast to cool, so the slicer slows it down. Ours ran at 143 mm/s where the real part had 200.
- **What worked:** cut the test piece out of the real model, and compare before printing: `python3 -m printgate compare real.gcode piece.gcode`.
- **How sure:** the slowdown was measured in the sliced files. The piece cut from the real part did reproduce the fault; the one we drew did not. It also differed in shape, so speed alone is not proven. [How to run an experiment](experiments.md).

## A printed hook or clip wobbles

- **Check:** does it copy every surface of the part it replaces, including the seat you cannot see? Ours had a tapered seat copied as a flat post, and stood 1.5 mm proud.
- **How sure:** On/off for the hook, by feel. [Evidence](../evidence/2026-12-17-hook-v3).
