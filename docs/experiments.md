# How to run an experiment here

The owner's words after the fifth test print: every real print went wrong, every test piece came out fine, and the fault could not even be reproduced. They were right, and these rules are what came out of it.

## The rules

1. **Reproduce first, fix second.** Until you can make the fault appear and disappear on purpose, you have a guess.
2. **Cut the test piece out of the real part** (`evidence/bucket-corner-pair/cut.scad` shows how). Do not draw a tidy version of it. Same surface, same slope, same wall, same height above the plate if you can afford it.
3. **Print two pieces on one plate.** A: the bad part, unchanged. It must come out bad again. B: the same piece with one thing changed. If A comes out clean, B means nothing, however good it looks.
4. **Check that the piece is printed like the real part, before printing it:**

   ```sh
   python3 -m printgate compare REAL.gcode PIECE.gcode --real-box 190,210,95,150,20,36 --piece-box 126,146,130,190,8,24
   ```

   Boxes are `x0,x1,y0,y1,z0,z1` in mm on the plate, around the fault; the two above are for the sliced files in the worked example, yours will differ. To get a sliced file from a model: `python3 -m printgate check part.stl --keep part.gcode`. Small pieces finish a layer too fast to cool, so the slicer slows them down; the `wall-steps` plate ran its outer wall at 143 mm/s where the bucket had 200, and nobody looked.
5. **Write down the printer's speed mode** (Silent, Standard, Sport, Ludicrous). It is not in any file. Silent halves the speeds shown in the sliced file.
6. **Write the prediction and the next step for every outcome before printing**, in `record.json` (`prediction`, `if`). If no outcome would change what you do next, do not print.
7. **Predict how bad, not only where.** Where has usually been right. On surfaces, how bad was wrong all four times: too mild for the drying rack and the second bucket, too harsh for the comb and the wall steps.
8. **The owner's eye decides.** "Not noticed", "visible but fine" or "bothers me". Photos show strings, steps and scars; they cannot prove a face is flat. Silence is not "fine": write "not asked".
9. **Make pieces tell themselves apart** (one notch, two notches), far from the spot under test.
10. **Do not explain a result afterwards and call it knowledge.** An explanation made after the print is a hypothesis for the next pair.

## Worked example: `evidence/bucket-corner-pair`

The bucket had a crack-like line on its lower curve. Guess: the wall there drifts between 1.50 and 1.42 mm, right at the limit where the slicer adds a full inner wall, so the inner wall ends at a slightly different place on every layer.

- A is that corner, cut from the same model file that printed badly (12 to 40 mm above the plate, 1 notch).
- B is the same corner with the wall at 1.6 mm on every layer (2 notches).
- Before printing: the slicer gives A the same speeds as the bucket (the bucket was then printed in Silent mode, the pair in Standard, so the real speeds differ); the inner wall ends within 0.5 mm (median, 74 layers) of where it ended on the bucket.
- 14 g and 29 minutes, against 81 g for the bucket.

Result: A came out with the same crack, B came out clean. It is the first fault here that can be switched on and off. One warning from the analysis: a first way of measuring the raggedness also reported it on B, which was clean. The measurement was wrong (it stopped at the edge of its own window). Always run a measurement on the good piece too.

## Adding a record

Copy any folder in `evidence/`. `python3 -m printgate evidence` prints the scoreboard and refuses a record with missing fields.

- `said_before_print`: true only if the text existed before the print started.
- `said`: the checks that reported something, before or after. `seen`: what came off the plate, with `source` saying who looked.
- `"rule": null` for a fault no check covers. `"severity": "faint"` for something visible that the owner does not mind; a check that stopped the print for it counts as a false alarm.
- `written_from_this`: checks that were written because of this print. They are left out of the score.
- Own designs: include the model and the sliced file. Other people's: link only.
