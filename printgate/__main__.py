import argparse
import json
import os
import shutil
import sys
import tempfile

from . import checks, conditions, evidence, gate, slicer


def cmd_check(a):
    path, warning = a.file, ""
    with tempfile.TemporaryDirectory() as tmp:
        low = a.file.lower()
        if not low.endswith((".gcode", ".gcode.3mf")):
            path = os.path.join(tmp, "plate.gcode")
            presets = (a.machine, a.process, a.filament) if not low.endswith(".3mf") or a.presets else (None, None, None)
            warning = slicer.slice_file(a.file, path, *presets, plate=a.plate)
        if a.keep and path != a.file:
            shutil.copy(path, a.keep)
        cfg, found = checks.run(path, a.plate if path == a.file else 1, a.printer)
    if warning:
        found.insert(0, checks.Finding("slicer-warning", "stop", "the slicer warned, find the exact spot before waving it off: " + warning))
    slip = gate.write_slip(a.file, found, a.ok) if a.slip else None
    passed = slip["pass"] if slip else not any(f.level == "stop" for f in found)
    if a.json:
        print(json.dumps({"pass": passed, "findings": [f.as_dict() for f in found]}, ensure_ascii=False, indent=1))
    else:
        print(f"{os.path.basename(a.file)}  {cfg.get('printer_model', '?')}  {cfg.get('total_time', '?')}")
        for f in found:
            print(f"{f.level.upper():5}{f.rule}: {f.text}")
            if f.where():
                print("      " + f.where())
        print("PASS" if passed else "STOP")
    return 0 if passed else 2


def cmd_project(a):
    changes = dict(kv.split("=", 1) for kv in a.set)
    slicer.make_project(a.files, a.out, a.machine, a.process, a.filament, changes)
    print(f"{a.out}: {len(a.files)} part(s), {a.machine}, {a.process}, {a.filament}" + "".join(f", {k}={v}" for k, v in changes.items()))
    print("now check it: python -m printgate check " + a.out + " --slip")
    return 0


def cmd_compare(a):
    boxes = [tuple(float(v) for v in b.split(",")) if b else None for b in (a.real_box, a.piece_box)]
    if any(b and len(b) != 6 for b in boxes):
        raise SystemExit("a box is x0,x1,y0,y1,z0,z1 in mm")
    rows = [conditions.measure(f, box=b) for f, b in zip((a.real, a.piece), boxes)]
    text, same = conditions.report(*rows)
    print(text)
    return 0 if same else 2


def main():
    ap = argparse.ArgumentParser(prog="printgate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a .gcode, sliced .gcode.3mf, project .3mf or .stl")
    c.add_argument("file")
    c.add_argument("--printer", help="stop if the file was sliced for another printer, e.g. P2S")
    c.add_argument("--plate", type=int, default=1)
    c.add_argument("--json", action="store_true")
    c.add_argument("--keep", metavar="FILE.gcode", help="keep the sliced file, e.g. for compare")
    c.add_argument("--slip", action="store_true", help="write a pass slip for the hook")
    c.add_argument("--ok", help="the owner's own words, after seeing the stops")
    c.add_argument("--presets", action="store_true", help="slice a project 3MF with the presets below instead of its own")
    p = sub.add_parser("project", help="build a project 3MF from STL files that opens without asking anything")
    p.add_argument("files", nargs="+")
    p.add_argument("-o", "--out", required=True, help="end the name in .3MF (capitals): macOS then keeps the running Studio")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="a process setting to change, e.g. brim_type=outer_only")
    for x in (c, p):
        x.add_argument("--machine", default="Bambu Lab P2S 0.4 nozzle")
        x.add_argument("--process", default="0.20mm Standard @BBL P2S")
        x.add_argument("--filament", default="Bambu PLA Basic @BBL P2S")
    m = sub.add_parser("compare", help="is a test piece printed the way the real part is? (two sliced files)")
    m.add_argument("real")
    m.add_argument("piece")
    m.add_argument("--real-box", help="only this region of the real part: x0,x1,y0,y1,z0,z1")
    m.add_argument("--piece-box", help="the same region on the test piece")
    sub.add_parser("hook", help="Claude Code PreToolUse hook (JSON on stdin)")
    sub.add_parser("evidence", help="print the scoreboard from evidence/")
    a = ap.parse_args()
    if a.cmd == "check":
        return cmd_check(a)
    if a.cmd == "project":
        return cmd_project(a)
    if a.cmd == "compare":
        return cmd_compare(a)
    if a.cmd == "hook":
        return gate.hook()
    print(evidence.markdown(evidence.load()))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, FileNotFoundError) as ex:
        print(f"error: {ex}", file=sys.stderr)
        sys.exit(1)
