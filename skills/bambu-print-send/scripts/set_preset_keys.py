#!/usr/bin/env python3
"""Copy a flattened preset JSON with some keys changed.

For CLI checks of changes the user approved, e.g. skirt_loops=10 for a purge,
support_top_z_distance=0.24, top_shell_thickness=1.2. A key that holds a list
(one value per extruder variant) gets the new value in every element. Unknown
keys are an error, so a typo can't silently do nothing.

Read-only on IN.json; writes only OUT.json.

usage: python3 -I set_preset_keys.py IN.json OUT.json key=value [key=value ...]
"""
import argparse
import json
import sys


def main():
    ap = argparse.ArgumentParser(description="Change keys in a flattened preset.")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("pairs", nargs="+", metavar="key=value")
    args = ap.parse_args()

    with open(args.src, encoding="utf-8") as f:
        preset = json.load(f)
    changes = []
    for pair in args.pairs:
        if "=" not in pair:
            sys.exit(f"not key=value: {pair}")
        key, value = pair.split("=", 1)
        if key not in preset:
            sys.exit(f"key not in preset: {key}")
        old = preset[key]
        preset[key] = [value] * len(old) if isinstance(old, list) else value
        changes.append(f"{key}: {old} -> {preset[key]}")
    with open(args.dst, "w", encoding="utf-8") as f:
        json.dump(preset, f, ensure_ascii=False, indent=1)
    print("\n".join(changes))


if __name__ == "__main__":
    main()
