#!/usr/bin/env python3
"""One-command CLI pre-slice of a Bambu Studio 3MF: slicer numbers, no GUI.

Runs the whole manual path of references/cli-verify.md in one go, on a copy of
the file: inspect_3mf.py -> flatten_preset.py (printer, process, filament) ->
overlay_author_diffs.py -> set_preset_keys.py (--skirt, --set) -> set_bed_type.py
(--bed) -> cli_slice.sh -> slice_report.py, plus scale_preset.py for
--silent-sim. Then prints one short fixed-order report, or exits non-zero with a
one-line reason. The known false successes (unflattened presets, a used slot
sliced with another filament, an override that did not reach the G-code,
supports converted to another type) are failures here.

Numbers only: never send the CLI's G-code to a printer. The input file is never
modified, the GUI is never opened, nothing is sent anywhere.

usage: python3 -I preslice.py FILE.3mf --filament NAME [--process NAME] [options]

  --filament NAME    filament preset, full name or the part before " @"
                     ("Bambu PETG Basic"); resolved for the printer
  --process NAME     process preset, full name or the part before " @"
                     (default: the file's own family, e.g. "0.16mm High Quality")
  --printer NAME     machine preset (default "Bambu Lab P2S 0.4 nozzle")
  --slots S          project filament slot(s) expected to print with that
                     filament: auto (default: what objects and paint use, as
                     inspect_3mf.py reports), all, or a list like 6 or 1,2
  --keep-author-diffs / --no-author-diffs
                     keep the author's modified process settings (default keep)
  --set key=value    change a process setting (repeatable)
  --bed NAME         plate type, e.g. "Textured PEI Plate"
  --skirt N          skirt loops
  --plate N          plate to slice (default 1)
  --silent-sim       also slice with speeds x0.5 and with speeds+accelerations x0.5
  --compare PROCESS  also slice with this process preset (repeatable)
  --workdir DIR      keep presets, logs and G-code here (default: a temp folder,
                     removed after a successful run)
  --json             print the report as JSON
  --jobs N           slices run at once (default 2); --timeout SEC per slice;
                     --profiles DIR for another vendor preset folder

Every slot is loaded with the one filament preset (as cli_slice.sh does); --slots
says which of them are expected to print, and a slice that prints with another
slot fails (explicit list) or is flagged (auto).
"""
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True   # importing slice_report.py must not leave __pycache__ in the skill

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PRINTER = "Bambu Lab P2S 0.4 nozzle"
DEFAULT_PROFILES = "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
HARMLESS_LOG_ERRORS = ("Invalid T command (T65535)",)

OBJECT_LINE = re.compile(
    r"^  object (\S+) (.*) instance (\d+): (size unknown|([\d.]+) x ([\d.]+) x ([\d.]+) mm)"
    r" \(W x D x H as placed\); scale X/Y/Z ([\d.]+) / ([\d.]+) / ([\d.]+)(.*); filament (\S+)$")
PLATE_LINE = re.compile(r"^Plate (\S+) (.*): (\d+) object instance\(s\)$")
OWN_SIZE = re.compile(r"^own size ([\d.]+) x ([\d.]+) x ([\d.]+) mm")
OLD_FORMAT = re.compile(r"old 3mf version ([\d.]+), need to keep old params")
SUPPORT_KEYS = ("support_type", "support_style")


class Fail(Exception):
    """A failure with a one-line reason for the caller."""


def one_line(text, limit=300):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


def last_line(*texts):
    for text in texts:
        lines = [ln for ln in (text or "").splitlines() if ln.strip()]
        if lines:
            return one_line(lines[-1])
    return "no output"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def show(value):
    """A preset value for the report: lists with equal elements collapse to one."""
    if isinstance(value, list):
        return str(value[0]) if value and all(v == value[0] for v in value) else "/".join(str(v) for v in value)
    return str(value)


def same_value(want, got):
    a, b = str(want).strip().strip('"'), str(got).strip().strip('"')
    bools = {"true": "1", "false": "0"}
    a, b = bools.get(a.lower(), a), bools.get(b.lower(), b)
    if a == b:
        return True
    try:    # numbers may be reformatted: 0.20 -> 0.2, and 20 -> 20% for percent settings
        return abs(float(a.rstrip("%")) - float(b.rstrip("%"))) < 1e-6
    except ValueError:
        return False


def in_effect(want, header_value):
    """Does the G-code header show this preset value? (lists: one per extruder variant)"""
    if isinstance(want, list):
        got = header_value.split(",")
        return bool(want) and all(same_value(w, g) for w, g in zip(want, got))
    return same_value(want, header_value)


# --- system presets -----------------------------------------------------------

def leaf_preset(profiles, kind, name):
    try:
        return read_json(os.path.join(profiles, kind, name + ".json"))
    except (OSError, ValueError):
        return None


def fits_printer(preset, printer):
    """True/False from compatible_printers, None when the preset does not say."""
    listed = preset.get("compatible_printers") if preset else None
    if not isinstance(listed, list) or not listed:
        return None
    return printer in listed


def selectable(preset):
    return preset is not None and str(preset.get("instantiation", "true")).lower() != "false"


def resolve_preset(profiles, kind, query, printer):
    """Exact preset name, or the one preset "QUERY @..." made for this printer."""
    exact = leaf_preset(profiles, kind, query)
    if exact is not None:
        if kind != "machine":
            if not selectable(exact):
                raise Fail(f"{kind} preset '{query}' is a base template, not a selectable preset")
            if fits_printer(exact, printer) is False:
                raise Fail(f"{kind} preset '{query}' is not for {printer} "
                           f"(it lists: {', '.join(exact['compatible_printers'][:4])})")
        return query
    folder = os.path.join(profiles, kind)
    try:
        names = sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json"))
    except OSError as e:
        raise Fail(f"cannot read the preset folder {folder}: {e}")
    if kind == "machine":
        words = [w for w in query.lower().split() if w not in ("bambu", "lab", "nozzle")]
        near = [n for n in names if any(w in n.lower().split() for w in words)
                and "template" not in n and selectable(leaf_preset(profiles, kind, n))][:8]
        raise Fail(f"machine preset '{query}' not found in {folder}" + (f"; similar: {'; '.join(near)}" if near else ""))

    def usable(n):
        p = leaf_preset(profiles, kind, n)
        return selectable(p) and fits_printer(p, printer)

    hits = [n for n in names if n.startswith(query + " @") and usable(n)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        raise Fail(f"{kind} preset '{query}' is ambiguous for {printer}: {'; '.join(hits)}")
    words = query.lower().split("@")[0].split()
    near = [n for n in names if all(w in n.lower() for w in words) and usable(n)]
    if not near and kind == "process":
        near = [n for n in names if usable(n)]
    raise Fail(f"{kind} preset '{query}' not found for {printer}"
               + (f"; presets for this printer: {'; '.join(near[:16])}" if near else "; list the folder " + folder))


# --- the 3MF ------------------------------------------------------------------

def parse_inspect(text):
    """Plates and objects from inspect_3mf.py's output."""
    plates, plate, obj = [], None, None
    for line in text.splitlines():
        m = PLATE_LINE.match(line)
        if m:
            plate = {"id": m.group(1), "objects": []}
            plates.append(plate)
            obj = None
            continue
        m = OBJECT_LINE.match(line)
        if m and plate is not None:
            sx, sy, sz = (float(m.group(i)) for i in (8, 9, 10))
            obj = {
                "name": m.group(2).strip("'\""),
                "size_mm": [float(m.group(i)) for i in (5, 6, 7)] if m.group(5) else None,
                "own_size_mm": None,
                "scale": [sx, sy, sz],
                "part_scales": m.group(11).strip() or None,
                "slot": int(m.group(12)) if m.group(12).isdigit() else None,
                "painted_slots": [], "effective_slot": None, "part_slots": [], "overrides": False,
            }
            plate["objects"].append(obj)
            continue
        if obj is None or not line.startswith("     "):
            continue
        detail = line.strip()
        m = OWN_SIZE.match(detail)
        if m:
            obj["own_size_mm"] = [float(v) for v in m.groups()]
        elif detail.startswith("PAINTED:"):
            listed = detail.rsplit("slot(s)", 1)[-1]
            obj["painted_slots"] = [int(v) for v in re.findall(r"\d+", listed)]
        elif detail.startswith("EFFECTIVE FILAMENT: slot "):
            obj["effective_slot"] = int(re.match(r"EFFECTIVE FILAMENT: slot (\d+)", detail).group(1))
        elif detail.startswith("object overrides:"):
            obj["overrides"] = True
        elif detail.startswith("part "):
            obj["overrides"] = True
            obj["part_slots"] += [int(v) for v in re.findall(r"'extruder': '(\d+)'", detail)]
    return plates


def predicted_slots(objects):
    """Filament slots the plate's objects and paint use, and why."""
    slots, unknown = set(), False
    for o in objects:
        if o["effective_slot"]:
            slots.add(o["effective_slot"])
            continue
        if o["slot"] is None:
            unknown = True
        else:
            slots.add(o["slot"])
        slots.update(o["painted_slots"])
        slots.update(o["part_slots"])
    if unknown or not slots:
        return None, "object filament unknown"
    if len(objects) == 1 and objects[0]["effective_slot"]:
        o = objects[0]
        return sorted(slots), f"every face is painted to slot {o['effective_slot']}; the object's own slot {o['slot']} prints nothing"
    if any(o["painted_slots"] or o["part_slots"] for o in objects):
        return sorted(slots), "objects, parts and paint"
    return sorted(slots), "the object's own slot" if len(objects) == 1 else "the objects' own slots"


# --- running things -----------------------------------------------------------

class Runner:
    def __init__(self, workdir):
        self.workdir = workdir
        self.env = dict(os.environ, TMPDIR=os.path.join(workdir, "tmp"))
        self.log = os.path.join(workdir, "steps.log")

    def note(self, text):
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(text.rstrip("\n") + "\n")

    def script(self, name, *args):
        """Run a sibling Python script isolated, in the work folder; return its stdout."""
        cmd = [sys.executable, "-I", os.path.join(HERE, name)] + [str(a) for a in args]
        try:
            p = subprocess.run(cmd, cwd=self.workdir, env=self.env, capture_output=True,
                               text=True, errors="replace", timeout=600)
        except subprocess.TimeoutExpired:
            raise Fail(f"{name} timed out")
        self.note(f"$ {name} {' '.join(str(a) for a in args)}\n{p.stdout}{p.stderr}")
        if p.returncode != 0:
            raise Fail(f"{name}: {last_line(p.stderr, p.stdout)}")
        return p.stdout

    def slice(self, tag, machine, process, filament, model, plate, timeout):
        """Run cli_slice.sh for one variant; return (exit code or 'timeout', its message)."""
        vdir = os.path.join(self.workdir, "slice_" + tag)
        cmd = ["sh", os.path.join(HERE, "cli_slice.sh"), vdir, machine, process, filament, model, str(plate)]
        p = subprocess.Popen(cmd, cwd=self.workdir, env=self.env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
        try:
            out, _ = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGTERM)   # only the group this call started
            except OSError:
                pass
            p.communicate()
            return "timeout", f"no result after {timeout} s"
        self.note(f"$ cli_slice.sh slice_{tag} ...\n{out}")
        return p.returncode, last_line(out)


def read_variant(runner, tag, plate, slice_report):
    """Numbers and G-code header of one finished slice."""
    vdir = os.path.join(runner.workdir, "slice_" + tag)
    out = os.path.join(vdir, "out")
    try:
        result = read_json(os.path.join(out, "result.json"))
    except (OSError, ValueError):
        raise Fail(f"slice {tag}: no readable result.json ({last_log_error(vdir)})")
    if result.get("return_code") != 0:
        raise Fail(f"slice {tag}: slicer return_code {result.get('return_code')}: "
                   f"{one_line(result.get('error_string', ''))}")
    plates = result.get("sliced_plates") or []
    if len(plates) != 1 or str(plates[0].get("id")) != str(plate):
        raise Fail(f"slice {tag}: expected plate {plate} alone in result.json, got "
                   f"{[p.get('id') for p in plates]}")
    p = plates[0]
    seconds = p.get("total_predication") or 0
    used = {f.get("id"): f.get("total_used_g", 0.0) for f in p.get("filaments", [])}
    if seconds <= 0 or not used or sum(used.values()) <= 0:
        raise Fail(f"slice {tag}: the result has no print time or no filament use")
    found, header, config = slice_report.read_header(out, p.get("id"))
    if not found:
        raise Fail(f"slice {tag}: no G-code found for plate {plate}")
    times = p.get("feature_type_times", {})
    support_s = times.get("Support", 0) + times.get("Support interface", 0)
    errors, old_format = [], None
    try:
        with open(os.path.join(vdir, "log.txt"), encoding="utf-8", errors="replace") as f:
            for ln in f:
                if "[error]" in ln and not any(h in ln for h in HARMLESS_LOG_ERRORS):
                    errors.append(ln.split("] ", 3)[-1].strip())
                m = OLD_FORMAT.search(ln)
                if m:
                    old_format = m.group(1)
    except OSError:
        pass
    return {
        "time_s": int(round(seconds)), "time": slice_report.hms(seconds),
        "grams": round(sum(used.values()), 2),
        "grams_by_slot": {str(k): round(v, 2) for k, v in sorted(used.items())},
        "layers": int(header["layers"]) if header.get("layers", "").isdigit() else None,
        "height_mm": header.get("height_mm"),
        "filament_changes": p.get("filament_change_times"),
        "support": bool(support_s) or config.get("enable_support") == "1",
        "support_type": config.get("support_type"), "support_time_s": int(round(support_s)),
        "slicer_warning": one_line(p.get("warning_message") or "", 200),
        "log_errors": [one_line(e, 160) for e in errors],
        "_config": config, "_used": sorted(used), "_old_format": old_format,
    }


def last_log_error(vdir):
    try:
        with open(os.path.join(vdir, "log.txt"), encoding="utf-8", errors="replace") as f:
            lines = [ln for ln in f if ln.strip()]
    except OSError:
        return "no CLI log"
    errors = [ln for ln in lines if "[error]" in ln and not any(h in ln for h in HARMLESS_LOG_ERRORS)]
    return last_line((errors or lines or ["empty CLI log"])[-1].split("] ", 3)[-1])


def check_variant(v, numbers, machine, filament_name, args, strict_keys):
    """The known false successes, checked against the G-code header. Returns notes."""
    tag, config = v["tag"], numbers["_config"]
    start, change = config.get("machine_start_gcode", ""), config.get("change_filament_gcode", "")
    if len(start) < 500 or not change.strip():
        raise Fail(f"slice {tag}: FALSE SUCCESS: generic start G-code or no filament-change G-code "
                   "(presets not flattened); numbers are worthless")
    wanted = [("printer_settings_id", machine.get("name")), ("print_settings_id", v["process"]),
              ("printer_model", machine.get("printer_model")),
              ("printer_structure", machine.get("printer_structure"))]
    if args.bed:
        wanted.append(("curr_bed_type", args.bed))
    for key, want in wanted:
        if want is not None and config.get(key, "").strip().strip('"') != str(want):
            raise Fail(f"slice {tag}: FALSE SUCCESS: G-code header has {key} = "
                       f"{one_line(config.get(key, '(missing)'), 60)}, wanted {want}")
    sliced_as = [s.strip().strip('"') for s in config.get("filament_settings_id", "").split(";")]
    for slot in numbers["_used"]:
        got = sliced_as[slot - 1] if isinstance(slot, int) and 1 <= slot <= len(sliced_as) else "(unknown)"
        if got != filament_name:
            raise Fail(f"slice {tag}: FALSE SUCCESS: used slot {slot} was sliced as '{got}', not '{filament_name}'")
    if numbers["support"]:
        for key in SUPPORT_KEYS:
            want = v["job"].get(key)
            if want is not None and key in config and not in_effect(want, config[key]):
                raise Fail(f"slice {tag}: FALSE SUCCESS: supports are on, but the CLI sliced {key} = "
                           f"{one_line(config[key], 40)} where the preset says {show(want)} (it converts support "
                           "settings of 3MFs saved by old Studio versions); support time and grams will not "
                           "match the GUI: get them there, or rerun with --set enable_support=0 for the "
                           "numbers without supports")
    confirmed, absent, derived = 0, [], []
    for key, want in v["expected"].items():
        if key.startswith(("support_", "tree_support_")) and not numbers["support"]:
            continue                      # no effect on a slice without supports
        if key not in config:
            absent.append(key)
        elif in_effect(want, config[key]):
            confirmed += 1
        elif key in strict_keys:
            raise Fail(f"slice {tag}: override not in effect: {key} wanted {show(want)}, "
                       f"G-code header has {one_line(config[key], 60)}")
        else:
            derived.append(f"{key} (header {one_line(config[key], 30)}, preset {show(want)})")
    if derived and not confirmed:
        raise Fail(f"slice {tag}: none of the changed settings reached the G-code (first: {derived[0]})")
    return confirmed, absent, derived


# --- report -------------------------------------------------------------------

def size_text(o):
    if not o["size_mm"]:
        return "size unknown"
    w, d, h = o["own_size_mm"] or o["size_mm"]
    text = f"{w:.1f} x {d:.1f} x {h:.1f} mm (W x D x H"
    if o["own_size_mm"]:
        pw, pd, ph = o["size_mm"]
        text += f", own axes; as placed {pw:.1f} x {pd:.1f} x {ph:.1f}"
    return text + ")"


def scale_text(o):
    sx, sy, sz = o["scale"]
    text = f"scale {sx:.3f}" if abs(sx - sy) < 1e-3 and abs(sx - sz) < 1e-3 else f"scale X/Y/Z {sx:.3f}/{sy:.3f}/{sz:.3f}"
    return text + (" " + o["part_scales"] if o["part_scales"] else "")


def numbers_text(n):
    slots = ", ".join(f"slot {k}: {g:.2f}" for k, g in n["grams_by_slot"].items())
    grams = f"{n['grams']:.2f} g" + (f" ({slots})" if len(n["grams_by_slot"]) > 1 else "")
    support = "no" if not n["support"] else f"YES ({n['support_type']}, {n['support_time_s'] // 60} min of it)"
    warnings = "; ".join(filter(None, [n["slicer_warning"]] + n["log_errors"][:2])) or "none"
    return (f"{n['time']} | {grams} | {n['layers']} layers | height {n['height_mm']} mm | "
            f"filament changes {n['filament_changes']} | support {support} | warnings {warnings}")


def text_report(r):
    f = r["file"]
    out = [f"PRESLICE OK  {f['name']}  sha256 {f['sha256'][:8]}..{f['sha256'][-8:]}  "
           f"plate {r['plate']} of {r['plates_in_file']}"]
    objects = r["objects"]
    for i, o in enumerate(objects[:3]):
        label = "object  :" if len(objects) == 1 else f"object {i + 1}:"
        out.append(f"{label} {o['name'][:40]!r} {size_text(o)}, {scale_text(o)}")
    if len(objects) > 3:
        out.append(f"          ... and {len(objects) - 3} more object(s) on this plate")
    out.append(f"printer : {r['printer']}  (file: {f['printer']})")
    out.append(f"process : {r['process']}  ({r['process_source']}; file: {f['process']})")
    s = r["slots"]
    rest = f"; the other {s['project_slots'] - len(s['expected'])} slot(s) are unused (same preset loaded)" \
        if s["project_slots"] > len(s["expected"]) else ""
    out.append(f"filament: {r['filament']} -> slot {', '.join(str(n) for n in s['expected'])} "
               f"of {s['project_slots']} ({s['why']}){rest}  (file: {s['file_filaments']})")
    out.append(f"bed     : {r['bed']}" + (f"  (file: {f['bed']})" if f["bed"] != r["bed"] else "  (as in the file)"))
    ov = r["overrides"]
    author = ", ".join(ov["author"]) or "none in the file"
    if not ov["author_kept"]:
        author = "NOT applied (--no-author-diffs): " + (", ".join(ov["author_keys"]) or "none in the file")
    out.append(f"overrides: author's process changes: {author}")
    out.append(f"           --skirt/--set: {', '.join(ov['set']) or 'none'}")
    if r["notes"]:
        out.append("notes   : " + "; ".join(r["notes"]))
    for i, v in enumerate(r["variants"], 1):
        out.append(f"[{i}] {v['process']}" + ("" if i == 1 else "  (--compare)"))
        out.append("    " + numbers_text(v))
        if v.get("silent"):
            a, b = v["silent"]["speeds"], v["silent"]["speeds_accels"]
            out.append(f"    Silent sim: speeds x0.5 -> {a['time']} (x{a['time_s'] / v['time_s']:.2f}); "
                       f"speeds+accelerations x0.5 -> {b['time']} (x{b['time_s'] / v['time_s']:.2f})")
    out.append("checks  : " + "; ".join(r["checks"]))
    out.append(f"workdir : {r['workdir']}")
    out.append("Numbers only: never send CLI G-code to a printer; slice the real job in the Studio GUI.")
    return "\n".join(out)


# --- main ---------------------------------------------------------------------

def parse_args():
    ap = argparse.ArgumentParser(
        description="One-command CLI pre-slice of a Bambu Studio 3MF (numbers only, no GUI).",
        usage="python3 -I preslice.py FILE.3mf --filament NAME [--process NAME] [--printer NAME] "
              "[--slots auto|all|N,N] [--no-author-diffs] [--set key=value]... [--bed NAME] [--skirt N] "
              "[--plate N] [--silent-sim] [--compare PROCESS]... [--workdir DIR] [--json]")
    ap.add_argument("file", help="Bambu Studio .3mf project (never modified)")
    ap.add_argument("--filament", required=True)
    ap.add_argument("--process")
    ap.add_argument("--printer", default=DEFAULT_PRINTER)
    ap.add_argument("--slots", default="auto")
    ap.add_argument("--keep-author-diffs", dest="author", action="store_true", default=True)
    ap.add_argument("--no-author-diffs", dest="author", action="store_false")
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="key=value")
    ap.add_argument("--bed")
    ap.add_argument("--skirt", type=int)
    ap.add_argument("--plate", type=int, default=1)
    ap.add_argument("--silent-sim", action="store_true")
    ap.add_argument("--compare", action="append", default=[], metavar="PROCESS")
    ap.add_argument("--workdir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--profiles", default=DEFAULT_PROFILES, help="vendor preset folder (default: Bambu Studio's BBL)")
    ap.add_argument("--timeout", type=int, default=1500, help="seconds allowed per slice (default 1500)")
    ap.add_argument("--jobs", type=int, default=2, help="slices run at once (default 2)")
    return ap.parse_args()


def make_workdir(args):
    if not args.workdir:
        return tempfile.mkdtemp(prefix="preslice-"), True
    base = os.path.abspath(args.workdir)
    os.makedirs(base, exist_ok=True)
    if not os.listdir(base):
        return base, False
    n = 1
    while os.path.exists(os.path.join(base, f"run-{n}")):
        n += 1
    path = os.path.join(base, f"run-{n}")
    os.makedirs(path)
    return path, False


def run(args, state):
    src = os.path.abspath(args.file)
    if not os.path.isfile(src):
        raise Fail(f"no such file: {src}")
    for pair in args.sets:
        if "=" not in pair:
            raise Fail(f"--set needs key=value, got: {pair}")
    if args.slots not in ("auto", "all") and not re.fullmatch(r"\d+(,\d+)*", args.slots):
        raise Fail(f"--slots is auto, all, or a list like 6 or 1,2; got: {args.slots}")
    if not os.path.isdir(args.profiles):
        raise Fail(f"preset folder not found: {args.profiles} (pass --profiles)")
    digest = sha256(src)

    workdir, temporary = make_workdir(args)
    state["workdir"], state["temporary"] = workdir, temporary
    for sub in ("model", "presets", "tmp"):
        os.makedirs(os.path.join(workdir, sub), exist_ok=True)
    runner = Runner(workdir)
    slice_report = load_sibling("slice_report.py")

    # 1. a private copy of the file; everything below reads the copy
    model = os.path.join(workdir, "model", "input.3mf")
    shutil.copyfile(src, model)
    try:
        with zipfile.ZipFile(model) as z:
            project = json.loads(z.read("Metadata/project_settings.config"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        raise Fail(f"not a Bambu Studio project 3MF ({one_line(e, 80)}); use the manual path")
    file_filaments = project.get("filament_settings_id") or []
    n_slots = len(file_filaments)
    if not n_slots:
        raise Fail("the project lists no filament slots; use the manual path")
    diffs = project.get("different_settings_to_system") or [""]
    author_keys = [k for k in diffs[0].split(";") if k]

    # 2. what is on the plate, and which slots it uses
    plates = parse_inspect(runner.script("inspect_3mf.py", model))
    plate = next((p for p in plates if p["id"] == str(args.plate)), None)
    if plate is None or not plate["objects"]:
        raise Fail(f"plate {args.plate} not found or empty (the file has plates: "
                   f"{', '.join(p['id'] for p in plates) or 'none readable'})")
    auto, why = predicted_slots(plate["objects"])
    if args.slots == "all" or (args.slots == "auto" and auto is None):
        expected = list(range(1, n_slots + 1))
        why = "--slots all" if args.slots == "all" else f"all slots, {why}"
    elif args.slots == "auto":
        expected, why = auto, "auto: " + why
    else:
        expected, why = sorted({int(v) for v in args.slots.split(",")}), "--slots"
    if any(s < 1 or s > n_slots for s in expected):
        raise Fail(f"slot(s) {expected} out of range: the project has {n_slots} filament slot(s)")

    # 3. presets: resolve names for this printer, flatten, overlay, set, scale
    printer = resolve_preset(args.profiles, "machine", args.printer, args.printer)
    file_process = str(project.get("print_settings_id") or "")
    process_query = args.process or file_process.split(" @")[0]
    try:
        main_process = resolve_preset(args.profiles, "process", process_query, printer)
    except Fail as e:
        raise Fail(str(e) if args.process else f"no --process given and the file's own family failed: {e}")
    processes = [main_process]
    for name in args.compare:
        resolved = resolve_preset(args.profiles, "process", name, printer)
        if resolved not in processes:
            processes.append(resolved)
    filament = resolve_preset(args.profiles, "filament", args.filament, printer)

    def preset(name):
        return os.path.join(workdir, "presets", name)

    runner.script("flatten_preset.py", args.profiles, "machine", printer, preset("machine.json"))
    runner.script("flatten_preset.py", args.profiles, "filament", filament, preset("filament.json"))
    machine = read_json(preset("machine.json"))
    pairs = ([f"skirt_loops={args.skirt}"] if args.skirt is not None else []) + args.sets
    set_keys = [p.split("=", 1)[0] for p in pairs]
    strict_keys = set()
    variants, overrides = [], {"author": [], "author_keys": author_keys, "author_kept": args.author, "set": []}
    for i, name in enumerate(processes, 1):
        base = preset(f"p{i}.json")
        runner.script("flatten_preset.py", args.profiles, "process", name, base)
        current = base
        if args.author and author_keys:
            runner.script("overlay_author_diffs.py", model, current, preset(f"p{i}_author.json"))
            current = preset(f"p{i}_author.json")
        if pairs:
            runner.script("set_preset_keys.py", current, preset(f"p{i}_job.json"), *pairs)
            current = preset(f"p{i}_job.json")
        system, job = read_json(base), read_json(current)
        if i == 1:
            authored = read_json(preset("p1_author.json")) if args.author and author_keys else system
            for k in author_keys if args.author else []:
                if k not in project:
                    overrides["author"].append(f"{k} (listed, no value in the file: skipped)")
                else:
                    was = "= preset" if system.get(k) == authored.get(k) else f"preset {show(system.get(k, 'unset'))}"
                    overrides["author"].append(f"{k}={show(authored[k])} ({was})")
            for k in dict.fromkeys(set_keys):
                overrides["set"].append(f"{k}={show(job[k])} (was {show(authored.get(k))})")
        strict_keys = set(set_keys) | (set(author_keys) if args.author else set())
        changed = {k: v for k, v in job.items() if system.get(k) != v or k in strict_keys}
        v = {"tag": f"p{i}", "process": name, "preset": current, "job": job, "expected": changed,
             "silent_of": None}
        variants.append(v)
        if args.silent_sim:
            for kind, flags in (("speeds", ["--speed", "0.5"]), ("speeds_accels", ["--speed", "0.5", "--accel", "0.5"])):
                path = preset(f"p{i}_silent_{kind}.json")
                runner.script("scale_preset.py", current, path, *flags)
                scaled = read_json(path)
                variants.append({"tag": f"p{i}_silent_{kind}", "process": name, "preset": path, "job": scaled,
                                 "expected": {k: val for k, val in scaled.items()
                                              if system.get(k) != val or k in strict_keys},
                                 "silent_of": v["tag"], "kind": kind})

    # 4. plate type on a second copy
    job_model, file_bed = model, str(project.get("curr_bed_type") or "?")
    if args.bed and args.bed != file_bed:
        job_model = os.path.join(workdir, "model", "job.3mf")
        runner.script("set_bed_type.py", model, job_model, args.bed)

    # 5. slice every variant (each in its own folder; cli_slice.sh keeps cwd, TMPDIR, datadir there)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {v["tag"]: pool.submit(runner.slice, v["tag"], preset("machine.json"), v["preset"],
                                         preset("filament.json"), job_model, args.plate, args.timeout)
                   for v in variants}
        codes = {tag: f.result() for tag, f in futures.items()}
    full_report = runner.script("slice_report.py", *[os.path.join(workdir, "slice_" + v["tag"]) for v in variants])
    with open(os.path.join(workdir, "slice_report.txt"), "w", encoding="utf-8") as f:
        f.write(full_report)
    if "SUSPICIOUS" in full_report:
        raise Fail("FALSE SUCCESS: slice_report.py flags generic G-code (presets not flattened); numbers are worthless")

    # 6. read and check
    numbers, confirmed, absent, derived = {}, 0, set(), []
    for v in variants:
        code, message = codes[v["tag"]]
        if code == "timeout":
            raise Fail(f"slice {v['tag']} ({v['process']}): {message}; raise --timeout")
        if code != 0 and not os.path.exists(os.path.join(workdir, "slice_" + v["tag"], "out", "result.json")):
            raise Fail(f"slice {v['tag']} ({v['process']}): CLI exit code {code}: "
                       f"{last_log_error(os.path.join(workdir, 'slice_' + v['tag']))}; {message}")
        n = read_variant(runner, v["tag"], args.plate, slice_report)
        if code != 0:
            raise Fail(f"slice {v['tag']}: CLI exit code {code} although result.json says success")
        c, a, d = check_variant(v, n, machine, filament, args, strict_keys)
        confirmed += c
        absent.update(a)
        derived += [x for x in d if x not in derived]
        numbers[v["tag"]] = n
    notes = []
    used_all = sorted({s for n in numbers.values() for s in n["_used"]})
    extra = [s for s in used_all if s not in expected]
    if extra and args.slots not in ("auto", "all"):
        raise Fail(f"the slice prints with slot(s) {extra}, outside --slots {args.slots}; "
                   "rerun with --slots auto or all and check the mapping")
    if extra:
        notes.append(f"WARNING the slice also prints with slot(s) {extra}, not predicted from objects and "
                     "paint (support or per-part filament?): check before mapping spools")
    idle = [s for s in expected if s not in used_all]
    if idle:
        notes.append(f"slot(s) {idle} expected to print but unused in the slice")

    rows = []
    for v in variants:
        n = {k: val for k, val in numbers[v["tag"]].items() if not k.startswith("_")}
        if v["silent_of"] is None:
            rows.append(dict(process=v["process"], tag=v["tag"], **n))
            continue
        parent = next(r for r in rows if r["tag"] == v["silent_of"])
        parent.setdefault("silent", {})[v["kind"]] = {"time_s": n["time_s"], "time": n["time"]}
        if abs(n["grams"] - parent["grams"]) > 0.05 or n["layers"] != parent["layers"]:
            notes.append(f"Silent sim of {v['process']} changed grams or layers ({n['grams']} g, {n['layers']} layers)")
        for extra_warning in filter(None, [n["slicer_warning"]] + n["log_errors"]):
            if extra_warning not in [parent["slicer_warning"]] + parent["log_errors"]:
                parent["log_errors"].append(f"(Silent sim {v['kind']}) {extra_warning}")

    filament_diffs = [f"filament {i}: {d}" for i, d in enumerate(diffs[1:-1], 1) if d.strip(";")]
    printer_diffs = [f"printer: {diffs[-1]}"] if len(diffs) > 1 and diffs[-1].strip(";") else []
    if filament_diffs or printer_diffs:
        notes.append("author's filament/printer changes not applied (as Discard in the GUI): "
                     + one_line(", ".join(filament_diffs + printer_diffs), 160))
    if any(o["overrides"] for o in plate["objects"]):
        notes.append("per-object or per-part settings in the file stay in force (inspect_3mf.py lists them)")
    if not args.bed:
        notes.append("plate type left as in the file; pass --bed to match the printer")
    if any(n["support"] for n in numbers.values()):
        notes.append("supports are on: compare support type and grams with the GUI (a CLI run once used "
                     "normal where the GUI used tree)")
    old_format = next((n["_old_format"] for n in numbers.values() if n["_old_format"]), None)
    if old_format:
        notes.append(f"3MF saved by Studio {old_format}: the CLI keeps old parameters for it (first-layer travel "
                     "acceleration, support conversion), so the GUI may differ slightly")
        derived = [d for d in derived if not d.startswith("initial_layer_travel_acceleration ")]
    if derived:
        notes.append("slicer used its own value for: " + "; ".join(derived[:3]))
    if sha256(src) != digest:
        raise Fail("the input file changed during the run; numbers discarded")

    config = numbers[variants[0]["tag"]]["_config"]
    checks = [f"G-code is for {config.get('printer_model')} ({config.get('printer_structure')}), "
              f"real start G-code ({len(config.get('machine_start_gcode', ''))} chars)",
              f"used slot(s) {', '.join(str(s) for s in used_all)} sliced as the requested filament",
              f"{confirmed} changed setting(s) confirmed in the G-code header"
              + (f" ({len(absent)} not shown there: {', '.join(sorted(absent)[:4])})" if absent else ""),
              "input file unchanged"]
    shown_bed = config.get("curr_bed_type", "?").strip().strip('"')
    return {
        "ok": True,
        "file": {"name": os.path.basename(src), "path": src, "sha256": digest,
                 "printer": str(project.get("printer_settings_id") or "?"), "process": file_process or "?",
                 "bed": file_bed},
        "plate": args.plate, "plates_in_file": len(plates),
        "objects": plate["objects"],
        "printer": config.get("printer_settings_id", printer).strip().strip('"'),
        "process": main_process,
        "process_source": "as given" if args.process == main_process else
                          (f"from --process '{args.process}'" if args.process else "auto: the file's own family"),
        "filament": filament,
        "slots": {"expected": expected, "why": why, "project_slots": n_slots, "used": used_all,
                  "file_filaments": "; ".join(sorted({str(file_filaments[s - 1]) for s in expected}))},
        "bed": shown_bed,
        "overrides": overrides,
        "notes": notes,
        "variants": rows,
        "checks": checks,
        "workdir": workdir,
    }


def load_sibling(name):
    spec = importlib.util.spec_from_file_location("_preslice_" + name[:-3], os.path.join(HERE, name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    args = parse_args()
    state = {"workdir": None, "temporary": False}
    try:
        report = run(args, state)
    except Fail as e:
        reason = one_line(e, 600)
    except Exception as e:  # a bug here must still give the caller one line
        reason = one_line(f"internal error: {type(e).__name__}: {e}", 600)
    else:
        if state["temporary"]:
            shutil.rmtree(state["workdir"], ignore_errors=True)
            report["workdir"] = "temp folder, removed (pass --workdir DIR to keep presets, logs and G-code)"
        print(json.dumps(report, ensure_ascii=False, indent=1) if args.json else text_report(report))
        return 0
    kept = ""
    if state["workdir"]:
        sliced = any(n.startswith("slice_") for n in os.listdir(state["workdir"]))
        if state["temporary"] and not sliced:     # failed before any slice: nothing worth keeping
            shutil.rmtree(state["workdir"], ignore_errors=True)
            state["workdir"] = None
        else:
            kept = f" [workdir kept: {state['workdir']}]"
    if args.json:
        print(json.dumps({"ok": False, "error": reason, "workdir": state["workdir"]}, ensure_ascii=False))
    print(f"PRESLICE FAILED: {reason}{kept}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
