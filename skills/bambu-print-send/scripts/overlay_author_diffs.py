#!/usr/bin/env python3
"""Lay a model author's process changes onto a flattened process preset.

A Bambu 3MF lists the settings its author changed relative to the system
presets in Metadata/project_settings.config, key "different_settings_to_system":
entry 0 is the process, then one entry per filament, the last is the printer.
This copies the values of the entry-0 keys from the 3MF onto a flattened
process preset for the target printer, which is what Bambu Studio does when you
switch printer and keep the author's changes. Filament and printer changes are
listed but not applied (in the GUI you discard the author's filament tweaks).

Read-only on its inputs; writes only OUT.json.

usage: python3 -I overlay_author_diffs.py MODEL.3mf FLAT_PROCESS.json OUT.json
"""
import argparse
import json
import sys
import zipfile


def main():
    ap = argparse.ArgumentParser(description="Apply a 3MF author's process changes to a flat preset.")
    ap.add_argument("model", help=".3mf project from the author")
    ap.add_argument("flat_process", help="flattened target-printer process preset (flatten_preset.py)")
    ap.add_argument("out")
    args = ap.parse_args()

    with zipfile.ZipFile(args.model) as z:
        project = json.loads(z.read("Metadata/project_settings.config"))
    with open(args.flat_process, encoding="utf-8") as f:
        flat = json.load(f)

    diffs = project.get("different_settings_to_system") or [""]
    keys = [k for k in diffs[0].split(";") if k]
    applied, skipped = [], []
    for k in keys:
        if k not in project:
            skipped.append(k)
            continue
        value = project[k]
        target = flat.get(k)
        # Presets for printers with several extruder variants hold lists; repeat a
        # single author value across them.
        if isinstance(target, list) and isinstance(value, list) and len(value) == 1 and len(target) > 1:
            value = value * len(target)
        elif isinstance(target, list) and not isinstance(value, list):
            value = [value] * len(target)
        flat[k] = value
        applied.append((k, value))

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(flat, f, ensure_ascii=False, indent=1)
    print("author's printer:", project.get("printer_settings_id"), "| process:", project.get("print_settings_id"))
    print("applied:", applied if applied else "none")
    if skipped:
        print("listed but no value in the 3MF (skipped):", skipped)
    print("filament changes (not applied):", diffs[1:-1])
    print("printer changes (not applied):", diffs[-1:] if len(diffs) > 1 else [])


if __name__ == "__main__":
    sys.exit(main())
