"""Is a test piece printed the way the real part is?

A small piece is not a small version of the real print: its layers finish too
soon, so the slicer slows them down to let them cool, and the defect you are
looking for may not show. Compare the sliced files before printing the piece.
The printer's own speed mode (Silent, Standard, ...) is not in these files: note it yourself.
"""
import collections
import math

from . import gcode

WATCH = ("Outer wall", "Inner wall", "Gap infill")
SPEED_OFF = 0.10   # more than this apart is printed differently. First guess, from two pairs of files
LAYER_OFF = 0.50


def measure(path, box=None, plate=1):
    """Length-weighted median speed per feature inside box, main fan setting there, and median seconds per layer."""
    x = y = 0.0
    feed, fan, z, feature = 0.0, 0.0, 0.0, ""
    speeds, fans, seconds = collections.defaultdict(list), collections.Counter(), collections.defaultdict(float)
    with gcode.open_text(path, plate) as f:
        for line in f:
            if line.startswith(";"):
                if line.startswith("; FEATURE:"):
                    feature = line[10:].strip()
                elif line.startswith("; Z_HEIGHT:"):
                    z = float(line[11:])
                continue
            words = line.split(";", 1)[0].split()
            if not words:
                continue
            if words[0] in ("M106", "M107"):
                args = {w[0]: float(w[1:]) for w in words[1:] if w[1:].replace(".", "", 1).isdigit()}
                if args.get("P", 1) == 1:
                    fan = args.get("S", 255.0) if words[0] == "M106" else 0.0
            if words[0] not in ("G0", "G1", "G2", "G3"):
                continue
            args = {}
            for w in words[1:]:
                try:
                    args[w[0]] = float(w[1:])
                except ValueError:
                    pass
            feed = args.get("F", feed)
            nx, ny = args.get("X", x), args.get("Y", y)
            length = math.hypot(nx - x, ny - y)  # a short arc is close enough to its chord here
            if z and length and feed:
                if box is None or box[4] <= z <= box[5]:
                    seconds[z] += length / (feed / 60)
                inside = box is None or (box[0] < nx < box[1] and box[2] < ny < box[3] and box[4] <= z <= box[5])
                if args.get("E", 0) > 0 and inside and feature not in gcode.NOT_PART:
                    speeds[feature].append((feed / 60, length))
                    fans[fan] += length
            x, y = nx, ny
    per_layer = sorted(seconds.values())
    return {"speed": {k: _median(v) for k, v in speeds.items()}, "fan": fans.most_common(1)[0][0] if fans else None,
            "layer_s": per_layer[len(per_layer) // 2] if per_layer else 0.0}


def _median(pairs):
    pairs = sorted(pairs)
    half, run = sum(n for _, n in pairs) / 2, 0.0
    for v, n in pairs:
        run += n
        if run >= half:
            return v


def report(real, piece):
    """Text table, and whether the piece stands in for the real part."""
    if not real["speed"] or not piece["speed"]:
        return f"Nothing is printed inside the box on the {'piece' if real['speed'] else 'real part'}. Check the box.", False
    rows, same = [], True

    def row(name, a, b, limit):
        nonlocal same
        if a is None and b is None:
            return
        off = a is None or b is None or abs(a - b) > limit * max(a, b, 1e-9)
        same = same and not off
        rows.append(f"{name:22}{'-' if a is None else round(a, 1):>10}{'-' if b is None else round(b, 1):>10}  {'DIFFERENT' if off else 'same'}")

    for k in WATCH:
        row(k + " mm/s", real["speed"].get(k), piece["speed"].get(k), SPEED_OFF)
    row("fan (0 to 255)", real["fan"], piece["fan"], SPEED_OFF)
    row("moving s per layer", real["layer_s"], piece["layer_s"], LAYER_OFF)
    head = f"{'':22}{'real':>10}{'piece':>10}"
    tail = ("The slicer prints both the same way. Still note the printer's speed mode, and whether the faces slope alike."
            if same else "The piece is not printed like the real part. A clean piece would prove nothing.")
    return "\n".join([head] + rows + [tail]), same
