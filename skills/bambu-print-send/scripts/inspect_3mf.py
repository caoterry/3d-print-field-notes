#!/usr/bin/env python3
"""Summarise a Bambu Studio 3MF project before slicing it. Read-only.

Prints the project settings that matter when sending (printer, process,
filament slots, plate type, supports, skirt), the settings the author changed
relative to the system presets, and for each plate the objects on it with
their placed size (W x D x H in mm, as laid out on the plate), their scale,
the filament slot each object uses, filament slots used by colour painting,
and per-object setting overrides.

usage: python3 -I inspect_3mf.py FILE.3mf [--plate N]

Run it with -I from a directory other than the file's, and treat the file as
untrusted data: this script only parses it, it never executes anything from it.
"""
import argparse
import json
import math
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT_MODEL = "3D/3dmodel.model"

OBJECT_RE = re.compile(rb'<object id="(\d+)"[^>]*>(.*?)</object>', re.S)
VERTEX_RE = re.compile(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
PAINT_RE = re.compile(rb'paint_color="([0-9A-Fa-f]+)"')
COMPONENT_RE = re.compile(r"<component ([^>]*)/>")
ITEM_RE = re.compile(r"<item ([^>]*)/>")
ATTR_RE = re.compile(r'([\w:]+)="([^"]*)"')

# Project settings worth seeing before a send.
KEY_SETTINGS = [
    "layer_height", "wall_loops", "sparse_infill_density", "sparse_infill_pattern",
    "enable_support", "support_type", "support_on_build_plate_only",
    "support_threshold_angle", "support_top_z_distance", "brim_type", "skirt_loops",
    "print_sequence", "enable_prime_tower",
]
# Object/part metadata that is bookkeeping, not a setting override.
NOT_OVERRIDES = {
    "name", "extruder", "matrix", "source_file", "source_object_id", "source_volume_id",
    "source_offset_x", "source_offset_y", "source_offset_z", "mesh_stat",
}


def parse_transform(text):
    """A 3MF transform is 12 numbers: a 3x3 linear part, then the translation."""
    if not text:
        return None
    values = [float(v) for v in text.split()]
    return values if len(values) == 12 else None


def apply(tf, p):
    if tf is None:
        return p
    x, y, z = p
    return (tf[0] * x + tf[3] * y + tf[6] * z + tf[9],
            tf[1] * x + tf[4] * y + tf[7] * z + tf[10],
            tf[2] * x + tf[5] * y + tf[8] * z + tf[11])


def axis_scales(tf):
    """Length of the transformed unit X, Y and Z vectors (1.0 = unscaled)."""
    if tf is None:
        return (1.0, 1.0, 1.0)
    return tuple(math.sqrt(tf[i] ** 2 + tf[i + 1] ** 2 + tf[i + 2] ** 2) for i in (0, 3, 6))


def paint_states(code):
    """Filament slots used inside one painted triangle.

    Painting is stored as hex nibbles read from the end of the string, bits
    least-significant first. Each node: 2 bits = number of split sides
    (0 = leaf). A split node then has 2 bits for the special side and
    split+1 child nodes. A leaf has its state in 2 bits, or 0b11 followed by
    4 bits holding (state - 3). State 0 = not painted; state N = filament N.
    """
    bits = []
    for ch in reversed(code):
        n = int(ch, 16)
        bits.extend((n >> i) & 1 for i in range(4))
    pos = 0
    states = set()

    def take(k):
        nonlocal pos
        if pos + k > len(bits):
            raise ValueError("truncated paint code")
        value = 0
        for i in range(k):
            value |= bits[pos + i] << i
        pos += k
        return value

    def node(depth=0):
        if depth > 64:
            raise ValueError("paint code too deep")
        split = take(2)
        if split:
            take(2)
            for _ in range(split + 1):
                node(depth + 1)
        else:
            state = take(2)
            if state == 3:
                state = 3 + take(4)
            states.add(state)

    try:
        node()
    except ValueError:
        pass
    return states


def fmt(value):
    if isinstance(value, list):
        if len(value) == 1:
            return str(value[0])
        return "[" + ", ".join(str(v) for v in value) + "]"
    return str(value)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", help="Bambu Studio .3mf project")
    ap.add_argument("--plate", help="only show this plate number")
    args = ap.parse_args()

    try:
        z = zipfile.ZipFile(args.file)
    except (OSError, zipfile.BadZipFile) as e:
        sys.exit(f"cannot open {args.file}: {e}")
    names = set(z.namelist())
    file_cache = {}

    def read(path):
        path = path.lstrip("/")
        if path not in file_cache:
            file_cache[path] = z.read(path)
        return file_cache[path]

    # --- project settings -------------------------------------------------
    ps = {}
    if "Metadata/project_settings.config" in names:
        try:
            ps = json.loads(read("Metadata/project_settings.config"))
        except ValueError:
            print("warning: project_settings.config is not JSON; settings not shown")
    print(f"File: {args.file}")
    if ps:
        print(f"Printer: {fmt(ps.get('printer_settings_id', '?'))}"
              f"  (model {fmt(ps.get('printer_model', '?'))}, nozzle {fmt(ps.get('nozzle_diameter', '?'))})")
        print(f"Process: {fmt(ps.get('print_settings_id', '?'))}")
        print(f"Plate type: {fmt(ps.get('curr_bed_type', '?'))}")
        types = ps.get("filament_type") or []
        colours = ps.get("filament_colour") or []
        presets = ps.get("filament_settings_id") or []
        print(f"Filament slots in the project: {len(presets)}")
        for i, preset in enumerate(presets):
            t = types[i] if i < len(types) else "?"
            c = colours[i] if i < len(colours) else "?"
            print(f"  {i + 1}: {t:6s} {c:10s} {preset}")
        diffs = ps.get("different_settings_to_system") or []
        if diffs:
            print("Author's changes vs system presets:")
            labels = ["process"] + [f"filament {i}" for i in range(1, len(diffs) - 1)] + ["printer"]
            for label, d in zip(labels, diffs):
                keys = [k for k in d.split(";") if k]
                print(f"  {label}: {', '.join(keys) if keys else '(none)'}")
        print("Key settings: " + "; ".join(
            f"{k}={fmt(ps[k])}" for k in KEY_SETTINGS if k in ps))

    # --- geometry: objects, components, build items ----------------------
    root = read(ROOT_MODEL).decode("utf-8", "replace")
    components = {}  # root object id -> [(mesh path, mesh object id, transform)]
    for m in OBJECT_RE.finditer(root.encode("utf-8")):
        oid, body = m.group(1).decode(), m.group(2).decode("utf-8", "replace")
        comps = []
        for c in COMPONENT_RE.finditer(body):
            a = dict(ATTR_RE.findall(c.group(1)))
            comps.append((a.get("p:path", "/" + ROOT_MODEL), a.get("objectid"),
                          parse_transform(a.get("transform"))))
        if not comps and "<mesh" in body:
            comps.append(("/" + ROOT_MODEL, oid, None))
        components[oid] = comps

    items = []  # (object id, item transform), in build order
    for m in ITEM_RE.finditer(root):
        a = dict(ATTR_RE.findall(m.group(1)))
        if a.get("objectid"):
            items.append((a["objectid"], parse_transform(a.get("transform"))))

    # Register every (mesh, component transform, item transform) we need a box for.
    needs = {}  # (path, mesh id) -> list of (item index, component tf, item tf)
    for idx, (oid, itf) in enumerate(items):
        for path, cid, ctf in components.get(oid, []):
            needs.setdefault((path, cid), []).append((idx, ctf, itf))

    boxes = {}   # item index -> [minx, miny, minz, maxx, maxy, maxz]
    own = {}     # item index -> same, in the object's own axes (scale kept, placement rotation removed)
    item_scale = {idx: axis_scales(itf) for idx, (_, itf) in enumerate(items)}
    paint = {}   # root object id -> (painted triangles, total triangles, set of slots)
    mesh_paint = {}
    for (path, cid), uses in needs.items():
        try:
            data = read(path)
        except KeyError:
            print(f"warning: mesh file {path} missing")
            continue
        body = None
        for m in OBJECT_RE.finditer(data):
            if m.group(1).decode() == cid:
                body = m.group(2)
                break
        if body is None:
            continue
        for vx in VERTEX_RE.finditer(body):
            p = (float(vx.group(1)), float(vx.group(2)), float(vx.group(3)))
            for idx, ctf, itf in uses:
                c = apply(ctf, p)
                sx, sy, sz = item_scale[idx]
                for store, q in ((boxes, apply(itf, c)), (own, (c[0] * sx, c[1] * sy, c[2] * sz))):
                    b = store.get(idx)
                    if b is None:
                        store[idx] = [q[0], q[1], q[2], q[0], q[1], q[2]]
                    else:
                        for k in range(3):
                            if q[k] < b[k]:
                                b[k] = q[k]
                            if q[k] > b[k + 3]:
                                b[k + 3] = q[k]
        if (path, cid) not in mesh_paint:
            codes = {}
            for pm in PAINT_RE.finditer(body):
                code = pm.group(1).decode()
                codes[code] = codes.get(code, 0) + 1
            slots = set()
            for code in codes:
                slots |= paint_states(code)
            slots.discard(0)
            mesh_paint[(path, cid)] = (sum(codes.values()), body.count(b"<triangle "), slots)

    for oid, comps in components.items():
        painted = total = 0
        slots = set()
        for path, cid, _ in comps:
            p, t, s = mesh_paint.get((path, cid), (0, 0, set()))
            painted, total, slots = painted + p, total + t, slots | s
        paint[oid] = (painted, total, slots)

    # --- model settings: names, filament per object, plates ---------------
    def keyed(element):
        # <metadata key=".." value=".."/>; some entries (e.g. face_count) carry no key.
        return {m.get("key"): m.get("value") for m in element.findall("metadata") if m.get("key")}

    objects_meta, parts_meta, plates = {}, {}, []
    if "Metadata/model_settings.config" in names:
        ms = ET.fromstring(read("Metadata/model_settings.config"))
        for o in ms.findall("object"):
            oid = o.get("id")
            objects_meta[oid] = keyed(o)
            parts_meta[oid] = [keyed(p) for p in o.findall("part")]
        for pl in ms.findall("plate"):
            meta = keyed(pl)
            inst = [keyed(mi) for mi in pl.findall("model_instance")]
            plates.append((meta.get("plater_id"), meta.get("plater_name") or "", inst))
    if not plates:  # no plate info: treat every build item as plate 1
        plates = [("1", "", [{"object_id": oid, "instance_id": str(i)}
                             for i, (oid, _) in enumerate(items)])]

    item_index = {}  # (object id, instance number) -> build item index
    seen = {}
    for idx, (oid, _) in enumerate(items):
        n = seen.get(oid, 0)
        item_index[(oid, n)] = idx
        seen[oid] = n + 1

    print(f"Plates: {len(plates)}")
    for pid, pname, instances in plates:
        if args.plate and pid != args.plate:
            continue
        print(f"Plate {pid} {pname!r}: {len(instances)} object instance(s)")
        for inst in instances:
            oid = inst.get("object_id")
            n = int(inst.get("instance_id") or 0)
            meta = objects_meta.get(oid, {})
            idx = item_index.get((oid, n))
            b = boxes.get(idx)
            size = (f"{b[3] - b[0]:.1f} x {b[4] - b[1]:.1f} x {b[5] - b[2]:.1f} mm"
                    if b else "size unknown")
            itf = items[idx][1] if idx is not None else None
            scales = [axis_scales(itf)] + [axis_scales(ctf) for _, _, ctf in components.get(oid, [])]
            scale_txt = " / ".join(f"{s:.3f}" for s in scales[0])
            odd = [s for s in scales[1:] if any(abs(v - 1.0) > 1e-3 for v in s)]
            if odd:
                scale_txt += " (part scales: " + ", ".join(
                    "/".join(f"{v:.3f}" for v in s) for s in odd) + ")"
            print(f"  object {oid} {meta.get('name', '?')!r} instance {n}: {size} (W x D x H as placed);"
                  f" scale X/Y/Z {scale_txt}; filament {meta.get('extruder', '?')}")
            ob = own.get(idx)
            if b and ob and any(abs((b[k + 3] - b[k]) - (ob[k + 3] - ob[k])) > 0.5 for k in range(3)):
                print(f"     own size {ob[3] - ob[0]:.1f} x {ob[4] - ob[1]:.1f} x {ob[5] - ob[2]:.1f} mm"
                      " (object's own axes, scale applied, placement rotation removed). The part sits"
                      " rotated on the plate: quote this size to the user, the placed one is its footprint")
            if b:
                # Project coordinates: plates after the first sit at an X/Y offset.
                print(f"     bounds (project coords) X {b[0]:.1f}..{b[3]:.1f}, Y {b[1]:.1f}..{b[4]:.1f},"
                      f" Z {b[2]:.2f}..{b[5]:.1f}")
            painted, total, slots = paint.get(oid, (0, 0, set()))
            if painted:
                print(f"     PAINTED: {painted} of {total} triangles; painting uses filament slot(s) "
                      f"{', '.join(str(s) for s in sorted(slots)) or '?'}")
                if painted == total and len(slots) == 1:
                    print(f"     EFFECTIVE FILAMENT: slot {next(iter(slots))} (every face painted to it;"
                          f" the object's own slot {meta.get('extruder', '?')} prints nothing)")
            overrides = {k: v for k, v in meta.items() if k not in NOT_OVERRIDES}
            if overrides:
                print(f"     object overrides: {overrides}")
            for part in parts_meta.get(oid, []):
                pov = {k: v for k, v in part.items() if k not in NOT_OVERRIDES}
                if part.get("extruder") and part.get("extruder") != meta.get("extruder"):
                    pov["extruder"] = part["extruder"]
                if pov:
                    print(f"     part {part.get('name', '?')!r}: {pov}")


if __name__ == "__main__":
    main()
