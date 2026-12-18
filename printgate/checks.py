"""The checks. Each one is fed the layers once, in order, and returns findings.

Every threshold below comes from a print listed in evidence/. Change one, and
rerun `python -m printgate evidence` to see which prints it stops explaining.
"""
import math
from dataclasses import asdict, dataclass



@dataclass
class Finding:
    rule: str
    level: str          # "stop" or "note"
    text: str
    length: float = 0.0  # mm of wall involved
    z: tuple = (0.0, 0.0)
    x: tuple = (0.0, 0.0)
    y: tuple = (0.0, 0.0)

    def where(self):
        if not self.length:
            return ""
        return (f"{self.length:.0f} mm of wall, {self.z[0]:.1f} to {self.z[1]:.1f} mm above the plate, "
                f"plate X {self.x[0]:.0f}..{self.x[1]:.0f} Y {self.y[0]:.0f}..{self.y[1]:.0f}")

    def as_dict(self):
        return asdict(self)


class Near:
    """Nearest stored point within r, on a grid."""
    def __init__(self, r):
        self.r, self.cells = r, {}

    def add(self, x, y, value=True):
        self.cells.setdefault((int(x // self.r), int(y // self.r)), []).append((x, y, value))

    def get(self, x, y):
        i, j, best, found = int(x // self.r), int(y // self.r), self.r * self.r, None
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                for px, py, v in self.cells.get((a, b), ()):
                    q = (px - x) ** 2 + (py - y) ** 2
                    if q <= best:
                        best, found = q, v
        return found


def clusters(points, cell):
    """Group (x, y, z, length) points that touch; return dicts sorted by length."""
    grid = {}
    for p in points:
        grid.setdefault(tuple(int(p[k] // cell) for k in range(3)), []).append(p)
    out, seen = [], set()
    for start in grid:
        if start in seen:
            continue
        seen.add(start)
        stack, got = [start], []
        while stack:
            c = stack.pop()
            got += grid[c]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        q = (c[0] + dx, c[1] + dy, c[2] + dz)
                        if q in grid and q not in seen:
                            seen.add(q)
                            stack.append(q)
        box = [(min(p[k] for p in got), max(p[k] for p in got)) for k in range(3)]
        out.append({"length": sum(p[3] for p in got), "x": box[0], "y": box[1], "z": box[2],
                    "levels": len({round(p[2], 3) for p in got})})
    return sorted(out, key=lambda c: -c["length"])


class WallInAir:
    """An outer wall with nothing under it that the slicer did not mark as an overhang.

    Usual cause: the part gets thinner than one line, the slicer silently skips
    those layers, and the layers above start on nothing.
    """
    rule = "wall-in-air"
    REACH = 0.6   # mm; anything extruded this close in the layer below counts as support
    LIST = 8.0    # mm; shorter spots are not listed
    STOP = 30.0   # mm; a 44 mm strip came off, 90 mm counting both its faces (purge-bucket-v2). The 30 itself is a guess, no print has tested it

    def __init__(self):
        self.below, self.points = None, []

    def layer(self, z, runs):
        here = Near(self.REACH)
        for _, pts in runs:
            for x, y, _l in pts:
                here.add(x, y)
        if self.below is not None:
            for f, pts in runs:
                if f == "Outer wall":
                    self.points += [(x, y, z, n) for x, y, n in pts if not self.below.get(x, y)]
        self.below = here

    def findings(self):
        return [Finding(self.rule, "stop" if c["length"] >= self.STOP else "note",
                        "outer wall printed on nothing, and not marked as an overhang", c["length"], c["z"], c["x"], c["y"])
                for c in clusters(self.points, 2.0) if c["length"] >= self.LIST]


class WallBacking:
    """Places where what sits behind the outer wall keeps flipping between a full inner wall and something else.

    One clean change leaves a faint line at most (wall-steps). It turns ugly when
    the wall stays close to the limit over a long stretch: the break then lands
    somewhere else on every layer (purge-bucket-v2). So this adds up how much wall
    flips from one layer to the next, and stays silent about a single tidy line.
    Both bad patches so far were on one part; a sloped face may matter as well.
    """
    rule = "wall-backing"
    REACH = 0.5    # mm; an inner wall this close counts as backing
    RUN = 4.0      # mm; shorter changes happen at every corner and are ignored
    LIST = 300.0   # mm; 272 was not noticed (purge-bucket-v1), 318 to 853 were (purge-bucket-v2)
    TALL = 10.0    # mm; flat boundaries (a floor, a chamfer) are a note, tall ones a stop
    EDGE = 5.0     # mm; a tidy edge at least this tall is listed as a note (18 mm tall on purge-bucket-v3, a faint line)

    def __init__(self):
        self.below, self.points, self.edges = None, [], []

    def _smooth(self, states, lengths):
        runs = []
        for s, n in zip(states, lengths):
            if runs and runs[-1][0] == s:
                runs[-1][1] += n
                runs[-1][2] += 1
            else:
                runs.append([s, n, 1])
        last, out = next((r[0] for r in runs if r[1] >= self.RUN), None), []
        for s, n, count in runs:
            if n >= self.RUN or last is None:
                last = s
            out += [last] * count
        return out

    def layer(self, z, runs):
        inner, here = Near(self.REACH), Near(self.REACH)
        for f, pts in runs:
            if f == "Inner wall":
                for x, y, _ in pts:
                    inner.add(x, y)
        loop = []
        for f, pts in runs + [("", [])]:
            if f == "Outer wall" and (not loop or math.dist(loop[-1][:2], pts[0][:2]) < 1.5):
                loop += pts
                continue
            states = self._smooth([inner.get(x, y) is not None for x, y, _ in loop], [p[2] for p in loop])
            for k in range(1, len(loop)):
                if states[k] != states[k - 1] and z > 2.5:
                    self.edges.append((loop[k][0], loop[k][1], z, 0.0))
            for (x, y, n), s in zip(loop, states):
                here.add(x, y, "backed" if s else "open")
                was = self.below.get(x, y) if self.below is not None and z > 2.5 else None
                if was and was != ("backed" if s else "open"):
                    self.points.append((x, y, z, n))
            loop = list(pts) if f == "Outer wall" else []
        self.below = here

    def findings(self):
        out = [Finding(self.rule, "stop" if c["z"][1] - c["z"][0] >= self.TALL else "note",
                       "the line count behind the outer wall changes here; expect a visible line",
                       c["length"], c["z"], c["x"], c["y"])
               for c in clusters(self.points, 4.0) if c["length"] >= self.LIST]

        def inside(c, f):
            return all(f_[0] - 4 <= c_[0] and c_[1] <= f_[1] + 4 for c_, f_ in ((c["x"], f.x), (c["y"], f.y), (c["z"], f.z)))
        for c in clusters(self.edges, 2.0):
            tall = c["z"][1] - c["z"][0]
            if tall >= self.EDGE and not any(inside(c, f) for f in out):
                out.append(Finding("wall-backing-edge", "note",
                                   "the wall is too thin for inner walls on one side of a tidy edge here; expect a faint line along it",
                                   tall, c["z"], c["x"], c["y"]))
        return out


class OverhangBand:
    """Wide bands the slicer itself prints as 'Overhang wall' without support."""
    rule = "overhang-band"
    LAYERS = 5        # this many layers in a row ...
    PER_LAYER = 10.0  # ... with this many mm per layer
    PLATE = 1.0       # mm; a band starting this low counts whatever its height

    def __init__(self):
        self.points = []

    def layer(self, z, runs):
        for f, pts in runs:
            if f == "Overhang wall":
                self.points += [(x, y, z, n) for x, y, n in pts]

    def findings(self):
        out = []
        for c in clusters(self.points, 2.0):
            per = c["length"] / c["levels"]
            if per >= self.PER_LAYER and (c["levels"] >= self.LAYERS or c["z"][0] <= self.PLATE):
                out.append(Finding(self.rule, "stop", f"unsupported overhang, about {per:.0f} mm per layer; expect droop or a rough edge",
                                   c["length"], c["z"], c["x"], c["y"]))
        return out


class WallStartJump:
    """Outer walls that start right after a long empty move on some layers and not on the layers between.

    On purge-bucket-v3 the outer wall of the back face started after a 158 mm
    empty move on 15 layers in three groups, and right after the inner wall on
    every other layer. Three short bars showed on the back, next to that corner,
    at those heights. Seen once. Why the start looks different is a guess: the
    nozzle loses a little plastic on the way. Shorter moves (46 and 47 mm, three
    other places on the same part) left nothing that shows in the photos.
    """
    rule = "wall-start-jump"
    JUMP = 100.0   # mm of empty move before the wall; 158 left bars, 47 did not (purge-bucket-v3). The 100 is a guess between the two
    LOOP = 60.0    # mm; shorter loops (holes, small posts) are ignored
    SAME = 4.0     # mm; starts this close on other layers count as the same place
    WINDOW = 10    # layers; a start without the jump this close above or below makes the jump layers stand out
    LAYERS = 3     # fewer jump layers than this at one place are not listed
    BAND = 10      # layers; a taller unbroken group is a zone, not a bar, and is not counted (4, 6 and 5 on purge-bucket-v3)

    def __init__(self):
        self.n, self.starts = 0, []   # [layer number, z, x, y, jump, loop length]

    def layer(self, z, runs):
        self.n += 1
        end, was = None, ""
        for f, pts in runs:
            if not pts:
                continue
            if f == "Outer wall":
                gap = math.dist(end, pts[0][:2]) if end else None
                if was == "Outer wall" and gap is not None and gap < 1.5 and self.starts and self.starts[-1][0] == self.n:
                    self.starts[-1][5] += sum(p[2] for p in pts)
                else:
                    self.starts.append([self.n, z, pts[0][0], pts[0][1], gap if gap is not None else 0.0, sum(p[2] for p in pts)])
            end, was = pts[-1][:2], f

    def findings(self):
        starts = [s for s in self.starts if s[5] >= self.LOOP and s[1] > 2.5]
        groups = []
        for s in starts:
            if s[4] < self.JUMP:
                continue
            for g in groups:
                if math.dist(g[-1][2:4], s[2:4]) <= self.SAME and s[0] - g[-1][0] <= self.WINDOW * 3:
                    g.append(s)
                    break
            else:
                groups.append([s])
        out = []
        for g in groups:
            lo, hi = g[0][0], g[-1][0]
            plain = [s for s in starts if s[4] < self.JUMP and lo - self.WINDOW <= s[0] <= hi + self.WINDOW
                     and min(math.dist(s[2:4], j[2:4]) for j in g) <= self.SAME]
            runs = [[g[0]]]
            for a, b in zip(g, g[1:]):
                if b[0] - a[0] > 1:
                    runs.append([])
                runs[-1].append(b)
            g = [s for r in runs if len(r) <= self.BAND for s in r]
            bands = sum(1 for r in runs if len(r) <= self.BAND)
            if len(g) < self.LAYERS or not plain:
                continue
            xs, ys = [s[2] for s in g], [s[3] for s in g]
            out.append(Finding(self.rule, "note",
                               f"the outer wall starts after a {max(s[4] for s in g):.0f} mm empty move on {len(g)} layers in {bands} group(s), "
                               "and without it on the layers between; expect a short bar next to the seam for each group",
                               len(g) * 1.0, (g[0][1], g[-1][1]), (min(xs), max(xs)), (min(ys), max(ys))))
        return out


def settings_findings(cfg, printer=None):
    out = []
    pattern = cfg.get("bottom_surface_pattern", "monotonic")
    if pattern not in ("monotonic", "monotonicline"):
        out.append(Finding("first-layer-pattern", "stop", f"first layer pattern is {pattern}, not the default; on a large flat face the corners may tear"))
    made_for = cfg.get("printer_model", "unknown")
    if printer and printer.lower() not in made_for.lower():
        out.append(Finding("wrong-printer", "stop", f"sliced for {made_for}, not {printer}"))
    return out


def run(path, plate=1, printer=None):
    from . import gcode
    cfg = gcode.settings(path, plate)
    checks = [WallInAir(), WallBacking(), OverhangBand(), WallStartJump()]
    for z, runs in gcode.layers(path, plate):
        for c in checks:
            c.layer(z, runs)
    found = settings_findings(cfg, printer)
    for c in checks:
        found += c.findings()
    return cfg, sorted(found, key=lambda f: (f.level != "stop", -f.length))


__all__ = ["Finding", "WallInAir", "WallBacking", "OverhangBand", "WallStartJump", "run", "settings_findings"]
