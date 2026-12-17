"""Stream Bambu Studio / OrcaSlicer G-code layer by layer. Standard library only."""
import io
import math
import re
import zipfile

NUM = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")
STEP = 0.5  # sample the path every STEP mm
NOT_PART = {"Custom", "Skirt", "Brim", "Prime tower"}


def open_text(path, plate=1):
    if path.lower().endswith(".3mf"):
        z = zipfile.ZipFile(path)
        name = f"Metadata/plate_{plate}.gcode"
        if name not in z.namelist():
            raise ValueError(f"{path}: no sliced plate {plate}. Slice it first.")
        return io.TextIOWrapper(z.open(name), encoding="utf-8", errors="ignore")
    return open(path, encoding="utf-8", errors="ignore")


def settings(path, plate=1):
    """The slicer's own settings, stored as '; key = value' comments."""
    out = {}
    with open_text(path, plate) as f:
        for line in f:
            if line.startswith("; ") and " = " in line:
                k, _, v = line[2:].partition(" = ")
                out.setdefault(k.strip(), v.strip().strip('"'))
            elif "total estimated time:" in line:
                out["total_time"] = line.split("total estimated time:")[1].strip()
    return out


def arc(x0, y0, x1, y1, i, j, clockwise, step=1.0):
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    if clockwise:
        while a1 >= a0 - 1e-9:
            a1 -= 2 * math.pi
    else:
        while a1 <= a0 + 1e-9:
            a1 += 2 * math.pi
    n = max(1, int(abs(a1 - a0) * r / step))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n)]
    return pts + [(x1, y1)]


def layers(path, plate=1):
    """Yield (z, runs). runs = [(feature, [(x, y, length), ...]), ...] in print order."""
    x = y = None
    z, feature, runs, started = 0.0, "", [], False
    with open_text(path, plate) as f:
        for line in f:
            if line.startswith(";"):
                if line.startswith("; FEATURE:"):
                    feature = line[10:].strip()
                elif line.startswith("; Z_HEIGHT:"):
                    if started:
                        yield z, runs
                    z, runs, started = float(line[11:]), [], True
                continue
            if line[:3] not in ("G1 ", "G2 ", "G3 "):
                continue
            d = {k: float(v) for k, v in NUM.findall(line.split(";", 1)[0])}
            nx, ny = d.get("X", x), d.get("Y", y)
            curved = line[1] != "1" and (d.get("I") or d.get("J"))
            moving = x is not None and nx is not None and y is not None and ny is not None and (nx != x or ny != y or curved)
            if started and d.get("E", 0) > 0 and moving and feature not in NOT_PART:
                if curved:
                    pts = arc(x, y, nx, ny, d.get("I", 0.0), d.get("J", 0.0), line[1] == "2")
                else:
                    pts = [(x, y), (nx, ny)]
                out = []
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    length = math.hypot(bx - ax, by - ay)
                    n = max(1, int(length / STEP))
                    out += [(ax + (bx - ax) * (k + 0.5) / n, ay + (by - ay) * (k + 0.5) / n, length / n) for k in range(n)]
                runs.append((feature, out))
            x, y = nx, ny
    if started:
        yield z, runs
