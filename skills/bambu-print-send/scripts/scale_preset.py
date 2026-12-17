#!/usr/bin/env python3
"""Copy a flattened process preset with its speeds and/or accelerations scaled.

For simulating the printer's Silent mode in a CLI slice (Bambu's speed-mode
table gives 50% for both): --speed 0.5 halves every mm/s speed, --accel 0.5
halves every acceleration, travel included. Percent values, flags, the
machine_* limits and a few keys that are not plain mm/s speeds are left alone.
The slice of "--speed 0.5 --accel 0.5" is the realistic Silent estimate; the
slice of "--speed 0.5" alone shows how much of the slowdown is acceleration.

Read-only on IN.json; writes only OUT.json.

usage: python3 -I scale_preset.py IN.json OUT.json [--speed F] [--accel F]
"""
import argparse
import json

# Keys ending in _speed that are flags, thresholds, percentages or Z moves.
SKIP = ("enable_overhang_speed", "slowdown_start_speed", "slowdown_end_speed",
        "travel_speed_z", "small_perimeter_speed", "vertical_shell_speed")


def scaled(old, factor):
    values = old if isinstance(old, list) else [old]
    new = []
    for v in values:
        try:
            x = float(v)
        except (TypeError, ValueError):
            new.append(v)          # "50%", "", nil: not a plain number
            continue
        y = x * factor
        new.append(str(int(y)) if y == int(y) else str(round(y, 3)))
    return new if isinstance(old, list) else new[0]


def scale_preset(preset, speed=None, accel=None):
    """Scale in place; return the list of "key old->new" changes."""
    changes = []
    for key in sorted(preset):
        if key.startswith("machine_") or key in SKIP:
            continue
        factor = None
        if speed is not None and key.endswith("_speed"):
            factor = speed
        elif accel is not None and key.endswith("_acceleration"):
            factor = accel
        if factor is None:
            continue
        old = preset[key]
        new = scaled(old, factor)
        if new != old:
            preset[key] = new
            first = lambda v: v[0] if isinstance(v, list) and v else v
            changes.append(f"{key} {first(old)}->{first(new)}")
    return changes


def main():
    ap = argparse.ArgumentParser(description="Scale speeds/accelerations of a flattened process preset.")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--speed", type=float, help="factor for every mm/s speed key, e.g. 0.5")
    ap.add_argument("--accel", type=float, help="factor for every acceleration key, e.g. 0.5")
    args = ap.parse_args()
    if args.speed is None and args.accel is None:
        ap.error("give --speed and/or --accel")

    with open(args.src, encoding="utf-8") as f:
        preset = json.load(f)
    changes = scale_preset(preset, args.speed, args.accel)
    with open(args.dst, "w", encoding="utf-8") as f:
        json.dump(preset, f, ensure_ascii=False, indent=1)
    print(f"{len(changes)} changes: " + "; ".join(changes))


if __name__ == "__main__":
    main()
