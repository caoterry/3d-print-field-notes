"""Pass slips: a file may be opened in the slicer only after it was checked, byte for byte.

The slip is keyed by the file's SHA-256, so editing the file voids it. A stop can
be overridden only with the owner's own words (--ok), never by the agent.
"""
import datetime
import hashlib
import json
import os
import re
import shlex
import sys


def home():
    return os.environ.get("PRINT_GATE_HOME") or os.path.join(os.path.expanduser("~"), ".printgate")


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def slip_path(sha):
    return os.path.join(home(), "slips", sha[:16] + ".json")


def write_slip(path, findings, ok=None):
    sha = digest(path)
    stops = [f.as_dict() for f in findings if f.level == "stop"]
    slip = {"file": os.path.basename(path), "sha256": sha, "pass": not stops or bool(ok), "owner_said": ok,
            "when": datetime.datetime.now().isoformat(timespec="minutes"), "stops": stops}
    os.makedirs(os.path.dirname(slip_path(sha)), exist_ok=True)
    with open(slip_path(sha), "w", encoding="utf-8") as f:
        json.dump(slip, f, ensure_ascii=False, indent=1)
    return slip


def why_not(command, cwd):
    """Reason to refuse this shell command, or None. Only `open ... .3mf` is looked at (macOS)."""
    parts = [m.group(0) for m in re.finditer(r"(?:^|[;&|\n(]\s*)open\s[^;&|\n]*", command)]
    hits = [p for p in parts if ".3mf" in p.lower() or (re.search(r"bambustudio|orcaslicer", p.lower()) and "$" in p)]
    for part in hits:
        words = [w for w in shlex.split(part.lstrip(";&|(\n ")) if w.lower().endswith(".3mf")]
        files = [os.path.join(cwd, os.path.expanduser(w)) for w in words]
        if not files or not all(os.path.isfile(f) for f in files):
            return "cannot tell which 3MF this opens; write the full path, no variables"
        for path in files:
            p = slip_path(digest(path))
            if not os.path.exists(p):
                return f"{os.path.basename(path)} has not been checked: run `python -m printgate check` on it first"
            with open(p, encoding="utf-8") as f:
                slip = json.load(f)
            if not slip["pass"]:
                return f"{os.path.basename(path)} did not pass; tell the owner first: " + "; ".join(s["rule"] + ": " + s["text"] for s in slip["stops"])
    return None


def hook():
    """Claude Code PreToolUse hook: JSON on stdin, a deny decision on stdout."""
    event = json.load(sys.stdin)
    try:
        reason = why_not((event.get("tool_input") or {}).get("command", ""), event.get("cwd", ""))
    except Exception as ex:  # a broken gate must not read as a pass
        reason = f"printgate hook failed: {ex!r}"
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
    return 0
