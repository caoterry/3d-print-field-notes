#!/usr/bin/env python3
"""Summarise Bambu Studio CLI slicing results and catch the known false success.

For each run prints, per plate: total time, grams per filament, filament
changes, layers, height, warnings, and the presets/plate/skirt/support settings
actually used (read from the G-code header). Flags G-code whose printer start
sequence or filament-change code is missing: the CLI exits 0 with "Success"
when it was given unflattened presets, and that G-code must never be printed.

usage: python3 -I slice_report.py OUTDIR [OUTDIR ...]
  OUTDIR: the --outputdir of a CLI run (holds result.json and plate_N.gcode or
          a .gcode.3mf). The WORKDIR of cli_slice.sh works too.
Read-only.
"""
import argparse
import glob
import io
import json
import os
import zipfile

CONFIG_KEYS = [
    "printer_model", "printer_structure", "printer_settings_id", "print_settings_id",
    "filament_settings_id", "curr_bed_type", "layer_height", "skirt_loops",
    "enable_support", "support_type", "support_top_z_distance",
]
HEADER_KEYS = {
    "total layer number": "layers",
    "max_z_height": "height_mm",
    "total filament weight [g] ": "grams",
    "total filament weight [g]": "grams",
}


def hms(seconds):
    s = int(round(seconds))
    return f"{s // 3600} h {s % 3600 // 60:02d} min {s % 60:02d} s"


def gcode_lines(outdir, plate_id):
    """Yield the G-code lines of one plate, from a loose file or the .gcode.3mf."""
    loose = os.path.join(outdir, f"plate_{plate_id}.gcode")
    if os.path.exists(loose):
        with open(loose, encoding="utf-8", errors="replace") as f:
            yield from f
        return
    for path in glob.glob(os.path.join(outdir, "*.gcode.3mf")):
        with zipfile.ZipFile(path) as z:
            member = f"Metadata/plate_{plate_id}.gcode"
            if member in z.namelist():
                with z.open(member) as raw:
                    yield from io.TextIOWrapper(raw, encoding="utf-8", errors="replace")
                return


def read_header(outdir, plate_id):
    header, config, found = {}, {}, False
    for line in gcode_lines(outdir, plate_id):
        found = True
        if line.startswith("; CONFIG_BLOCK_END"):
            break
        if not line.startswith("; "):
            continue
        body = line[2:].rstrip("\n")
        if " = " in body:
            key, value = body.split(" = ", 1)
            config[key] = value
        elif ":" in body:
            key, value = body.split(":", 1)
            if key in HEADER_KEYS:
                header[HEADER_KEYS[key]] = value.strip()
    return found, header, config


def report(outdir):
    if os.path.exists(os.path.join(outdir, "out", "result.json")):
        outdir = os.path.join(outdir, "out")
    print(f"== {outdir}")
    try:
        with open(os.path.join(outdir, "result.json"), encoding="utf-8") as f:
            result = json.load(f)
    except (OSError, ValueError) as e:
        print(f"   no readable result.json: {e}")
        return
    rc = result.get("return_code")
    print(f"   return_code {rc}: {result.get('error_string', '')}")
    for plate in result.get("sliced_plates", []):
        pid = plate.get("id")
        grams = [f"filament {f.get('id')}: {f.get('total_used_g', 0):.2f} g" for f in plate.get("filaments", [])]
        total_g = sum(f.get("total_used_g", 0) for f in plate.get("filaments", []))
        times = plate.get("feature_type_times", {})
        support_s = times.get("Support", 0) + times.get("Support interface", 0)
        print(f"   plate {pid}: {hms(plate.get('total_predication', 0))} total, {total_g:.2f} g "
              f"({'; '.join(grams)}), filament changes {plate.get('filament_change_times', '?')}")
        if support_s:
            print(f"      time printing support: {hms(support_s)}")
        print(f"      warnings: {plate.get('warning_message') or 'none'}")
        for obj in plate.get("objects", []):
            b = obj.get("bbox", {})
            print(f"      object {obj.get('name')!r}: {b.get('width', 0):.1f} x {b.get('depth', 0):.1f} x "
                  f"{b.get('height', 0):.1f} mm (incl. support/skirt footprint)")
        found, header, config = read_header(outdir, pid)
        if not found:
            print("      (no G-code found for this plate; settings not checked)")
            continue
        print(f"      layers {header.get('layers', '?')}, max height {header.get('height_mm', '?')} mm")
        for key in CONFIG_KEYS:
            if key in config:
                print(f"      {key} = {config[key]}")
        # Which preset each filament slot that is actually used was sliced with: a slot
        # left on the project's own filament (not passed to --load-filaments) shows here.
        presets = [p.strip().strip('"') for p in config.get("filament_settings_id", "").split(";")]
        for f in plate.get("filaments", []):
            i = f.get("id")
            if isinstance(i, int) and 1 <= i <= len(presets):
                print(f"      used filament slot {i} sliced as: {presets[i - 1]}")
        start = config.get("machine_start_gcode", "")
        change = config.get("change_filament_gcode", "")
        if len(start) < 500 or not change.strip():
            print("      !! SUSPICIOUS: printer start G-code is very short or filament-change G-code is empty.")
            print("         The presets were probably not flattened. Do not trust these numbers;"
                  " never print this file.")


def main():
    ap = argparse.ArgumentParser(description="Summarise Bambu Studio CLI slicing results.")
    ap.add_argument("dirs", nargs="+")
    for d in ap.parse_args().dirs:
        report(d)


if __name__ == "__main__":
    main()
