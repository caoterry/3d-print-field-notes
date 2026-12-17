#!/usr/bin/env python3
"""Copy a Bambu 3MF with a different plate type, for CLI checks only.

Changes only "curr_bed_type" in Metadata/project_settings.config (the JSON is
re-serialised, so its formatting changes). Use the copy for CLI slicing; in the
GUI just pick the plate type. Never send the CLI result to a printer.

usage: python3 -I set_bed_type.py IN.3mf OUT.3mf "Textured PEI Plate"
"""
import argparse
import json
import os
import sys
import zipfile


def main():
    ap = argparse.ArgumentParser(description="Copy a 3MF with another plate type.")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("bed", help='e.g. "Textured PEI Plate", "Cool Plate", "High Temp Plate"')
    args = ap.parse_args()
    if os.path.exists(args.dst):
        sys.exit(f"refusing to overwrite {args.dst}")

    with zipfile.ZipFile(args.src) as zin, zipfile.ZipFile(args.dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "Metadata/project_settings.config":
                project = json.loads(data)
                print("curr_bed_type:", project.get("curr_bed_type"), "->", args.bed)
                project["curr_bed_type"] = args.bed
                data = json.dumps(project, ensure_ascii=False, indent=4).encode("utf-8")
            zout.writestr(info, data)


if __name__ == "__main__":
    main()
