"""evidence/<date>-<name>/record.json: what the tool said, and what came off the plate."""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evidence")
NEED = ("id", "printed", "printer", "filament", "design", "said_before_print", "said", "seen")


def load(root=ROOT):
    out = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name, "record.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
            missing = [k for k in NEED if k not in r]
            if missing or r["id"] != name:
                raise ValueError(f"{p}: missing {missing}" if missing else f"{p}: id does not match the folder")
            out.append(r)
    return out


def score(records):
    """Per rule: prints where it was right, said something false, or missed something; and how many were called in advance."""
    table = {}
    for r in records:
        if r.get("pending"):
            continue
        seen = {s["rule"] for s in r["seen"] if s.get("rule") and s.get("severity") != "faint"}  # nobody minded
        said, source = set(r["said"]), set(r.get("written_from_this", []))
        for rule in said | seen:
            row = table.setdefault(rule, {"hit": 0, "false alarm": 0, "miss": 0, "in advance": 0, "source": 0})
            if rule in source:  # the check was written because of this print, so finding it again proves nothing
                row["source"] += 1
                continue
            kind = "hit" if rule in said & seen else "false alarm" if rule in said else "miss"
            row[kind] += 1
            row["in advance"] += bool(r["said_before_print"])
        for w in r.get("wrong", []):  # right about one spot, wrong about another
            table[w["rule"]]["false alarm"] += 1
    return table


def markdown(records):
    out = ["| Print | What the tool said | What came off the plate | Said before printing? |", "|---|---|---|---|"]
    for r in records:
        if r.get("pending"):
            out.append(f"| {r['id']} | {', '.join(r['said']) or 'pass'} | not printed yet. Prediction: {r['prediction']} | yes |")
            continue
        seen = "; ".join(s["what"] + (" (faint, not a problem)" if s.get("severity") == "faint" else "" if s.get("rule") else " (no check covers this)") for s in r["seen"]) or r.get("clean", "nothing reported")
        seen += "".join("; WRONG: " + w["what"] for w in r.get("wrong", []))
        out.append(f"| {r['id']} | {', '.join(r['said']) or 'pass'} | {seen} | {'yes' if r['said_before_print'] else 'no'} |")
    out += ["", "| Check | Right | False alarm | Missed | Of these, said before printing | Prints it was written from (not counted) |", "|---|---|---|---|---|---|"]
    for rule, n in sorted(score(records).items()):
        out.append(f"| {rule} | {n['hit']} | {n['false alarm']} | {n['miss']} | {n['in advance']} | {n['source']} |")
    blind = [s["what"] for r in records for s in r["seen"] if not s.get("rule")]
    out += ["", f"Defects no check covers: {len(blind)}" + "".join("\n- " + b for b in blind)]
    return "\n".join(out)
