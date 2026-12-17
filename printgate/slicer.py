"""Slice with the Bambu Studio that is already installed.

No presets are shipped here. They are read from the user's own copy of Bambu
Studio and flattened, because its command line does not resolve `inherits`.
"""
import json
import os
import shutil
import subprocess
import tempfile
import zipfile

APP = "/Applications/BambuStudio.app/Contents"
BIN = os.environ.get("BAMBU_STUDIO_BIN", APP + "/MacOS/BambuStudio")
PROFILES = os.environ.get("BAMBU_STUDIO_PROFILES", APP + "/Resources/profiles/BBL")
IDENTITY = ("name", "type", "from", "setting_id", "filament_id", "description")


def flatten(kind, name, depth=0):
    if depth > 32:
        raise ValueError(f"preset chain too deep at {name}")
    path = os.path.join(PROFILES, kind, name + ".json")
    if not os.path.exists(path):
        words = name.lower().split()
        known = sorted(f[:-5] for f in os.listdir(os.path.join(PROFILES, kind)) if all(w in f.lower() for w in words)) if os.path.isdir(os.path.join(PROFILES, kind)) else []
        raise ValueError(f"no {kind} preset called '{name}'" + (". Did you mean: " + "; ".join(known[:6]) if known else ""))
    with open(path, encoding="utf-8") as f:
        preset = json.load(f)
    out = flatten(kind, preset["inherits"], depth + 1) if preset.get("inherits") else {}
    for inc in preset.get("include") or []:
        out.update({k: v for k, v in flatten(kind, inc, depth + 1).items() if k not in IDENTITY})
    out.update({k: v for k, v in preset.items() if k not in ("inherits", "include", "instantiation")})
    if depth == 0:
        out.update({"name": preset["name"], "from": "system", "inherits": ""})
    return out


def _run(args, work, machine=None, process=None, filament=None, overrides=None):
    """Run Bambu Studio's command line inside work, away from the user's own configuration. Returns its result.json."""
    if not os.path.exists(BIN):
        raise FileNotFoundError(f"Bambu Studio not found at {BIN}; set BAMBU_STUDIO_BIN")
    for d in ("data", "out"):
        os.makedirs(os.path.join(work, d))
    cmd = [BIN, "--datadir", os.path.join(work, "data"), "--debug", "2"]
    if machine:
        files = {}
        for kind, name in (("machine", machine), ("process", process), ("filament", filament)):
            preset = flatten(kind, name)
            if kind == "process":
                preset.update(overrides or {})
            files[kind] = os.path.join(work, kind + ".json")
            with open(files[kind], "w", encoding="utf-8") as f:
                json.dump(preset, f)
        cmd += ["--orient", "0", "--arrange", "1", "--allow-rotations=0", "--curr-bed-type", "Textured PEI Plate",
                "--load-settings", files["machine"] + ";" + files["process"], "--load-filaments", files["filament"]]
    with open(os.path.join(work, "log.txt"), "w") as log:
        subprocess.run(cmd + ["--outputdir", os.path.join(work, "out")] + args, cwd=work, stdout=log, stderr=subprocess.STDOUT)
    for p in (os.path.join(work, "out", "result.json"), os.path.join(work, "result.json")):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return {}


def slice_file(src, out, machine=None, process=None, filament=None, overrides=None, plate=1):
    """Slice src to the G-code file out. With no presets, a project 3MF keeps its own settings.
    Returns the slicer's warning text, or ''. """
    work = tempfile.mkdtemp(prefix="printgate-")
    try:
        result = _run(["--slice", str(plate), os.path.abspath(src)], work, machine, process, filament, overrides)
        made = os.path.join(work, "out", f"plate_{plate}.gcode")
        if not os.path.exists(made):
            raise RuntimeError("slicing failed: " + result.get("error_string", "no result"))
        shutil.copy(made, out)
        return ((result.get("sliced_plates") or [{}])[0].get("warning_message") or "").strip()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def make_project(stls, out, machine, process, filament, overrides=None):
    """Put STL files on one plate and save a project that already belongs to this printer and filament,
    so that opening it asks nothing."""
    work = tempfile.mkdtemp(prefix="printgate-")
    try:
        result = _run(["--export-3mf", "project.3mf"] + [os.path.abspath(p) for p in stls], work, machine, process, filament, overrides)
        made = [p for p in (os.path.join(work, "out", "project.3mf"), os.path.join(work, "project.3mf")) if os.path.exists(p)]
        if not made:
            raise RuntimeError("no project written: " + result.get("error_string", "no result"))
        with zipfile.ZipFile(made[0]) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
            for name in zin.namelist():
                data = zin.read(name)
                if name == "Metadata/project_settings.config" and overrides:
                    # On opening, Studio resets every value that is not listed here to the system preset.
                    cfg = json.loads(data)
                    cfg["different_settings_to_system"] = [";".join(sorted(overrides)), "", ""]
                    data = json.dumps(cfg, indent=4, ensure_ascii=False)
                zout.writestr(name, data)
    finally:
        shutil.rmtree(work, ignore_errors=True)
