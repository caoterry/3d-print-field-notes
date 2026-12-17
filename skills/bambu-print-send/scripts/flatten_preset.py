#!/usr/bin/env python3
"""Flatten a Bambu Studio system preset into one complete JSON for the CLI.

System presets build on each other through "inherits" (a parent preset) and
"include" (shared templates such as start/end G-code). The desktop CLI does not
resolve those chains: given a raw preset it still exits 0 with "Success" but
writes G-code for a generic printer. This script resolves the chain and writes
a single JSON usable with --load-settings / --load-filaments.

Read-only on the profile folder; writes only OUT.json.

usage: python3 -I flatten_preset.py PROFILE_DIR {machine,process,filament} "PRESET NAME" OUT.json [--include-last]

  PROFILE_DIR  the vendor folder, e.g. on macOS
               /Applications/BambuStudio.app/Contents/Resources/profiles/BBL
  --include-last  let included templates override the preset's own keys
                  (default: the preset's own keys win, which matched the GUI)
"""
import argparse
import json
import os
import sys

META = {"inherits", "include", "instantiation"}
# Identity keys of an included template must not overwrite the preset's identity.
TEMPLATE_IDENTITY = ("name", "type", "from", "setting_id", "filament_id", "description")


def load(root, kind, name):
    path = os.path.join(root, kind, name + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        sys.exit(f"preset not found: {path}")


def flatten(root, kind, name, include_last, chain, depth=0):
    if depth > 32:
        sys.exit("inheritance chain too deep (loop?): " + " <- ".join(chain))
    preset = load(root, kind, name)
    chain.append(name)
    out = {}
    parent = preset.get("inherits")
    if parent:
        out.update(flatten(root, kind, parent, include_last, chain, depth + 1))
    own = {k: v for k, v in preset.items() if k not in META}
    included = {}
    for inc in preset.get("include") or []:
        values = flatten(root, kind, inc, include_last, chain, depth + 1)
        for k in TEMPLATE_IDENTITY:
            values.pop(k, None)
        included.update(values)
    if include_last:
        out.update(own)
        out.update(included)
    else:
        out.update(included)
        out.update(own)
    return out


def main():
    ap = argparse.ArgumentParser(description="Flatten a Bambu Studio system preset for the CLI.")
    ap.add_argument("profile_dir")
    ap.add_argument("kind", choices=["machine", "process", "filament"])
    ap.add_argument("name", help='preset name without .json, e.g. "0.20mm Standard @BBL P2S"')
    ap.add_argument("out")
    ap.add_argument("--include-last", action="store_true")
    args = ap.parse_args()

    chain = []
    flat = flatten(args.profile_dir, args.kind, args.name, args.include_last, chain)
    leaf = load(args.profile_dir, args.kind, args.name)
    flat["name"] = leaf["name"]
    flat["from"] = "system"
    flat["inherits"] = ""
    for k in ("type", "setting_id"):
        if k in leaf:
            flat[k] = leaf[k]
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(flat, f, ensure_ascii=False, indent=1)
    print(f"{args.kind}: {args.name}: {len(flat)} keys; chain = {' <- '.join(chain)}")


if __name__ == "__main__":
    main()
