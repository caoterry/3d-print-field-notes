#!/usr/bin/env python3
"""Copy a Bambu Studio 3MF without its colour painting.

Removes every paint_color="..." attribute from the model files, so each object
prints entirely in its own filament. Support painting (paint_supports) and seam
painting (paint_seam) are left alone; geometry and every other byte stay as
they were. Use it to print a painted multi-colour model in one colour: mapping
both colours to the same spool instead still makes the slicer plan filament
swaps for the painted faces.

usage: python3 -I strip_paint.py IN.3mf OUT.3mf
"""
import argparse
import os
import re
import sys
import zipfile

PAINT_ATTR = re.compile(rb'\s+paint_color="[^"]*"')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", help="input .3mf (not modified)")
    ap.add_argument("dst", help="output .3mf (must not exist)")
    args = ap.parse_args()
    if os.path.exists(args.dst):
        sys.exit(f"refusing to overwrite {args.dst}")
    if os.path.abspath(args.src) == os.path.abspath(args.dst):
        sys.exit("output must differ from input")

    total = 0
    with zipfile.ZipFile(args.src) as zin, zipfile.ZipFile(args.dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.endswith(".model") and b"paint_color=" in data:
                data, n = PAINT_ATTR.subn(b"", data)
                total += n
                print(f"{info.filename}: removed {n} paint_color attributes")
            zout.writestr(info, data)
    print(f"total removed: {total} -> {args.dst}")
    if total:
        print("In Studio, delete the filament slots that are now unused before slicing.")


if __name__ == "__main__":
    main()
