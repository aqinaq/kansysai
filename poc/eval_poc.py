"""Run the PoC on data/commands.json and check criteria P1, P2, P4, P5 (P3 is the unit tests).

python eval_poc.py              # validator v2 (with the scope rule)
python eval_poc.py --no-scope   # validator v1
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from never_invent.baseline import extract as baseline_extract
from never_invent.dates import parse_due
from never_invent.names import match_member, members_from
from never_invent.text import content_stems
from never_invent.validator import validate

HERE = Path(__file__).parent
FIELDS = ("assignee", "due", "priority")


def load():
    data = json.loads((HERE / "data" / "commands.json").read_text(encoding="utf-8"))
    tz = ZoneInfo(data["timezone"])
    now = datetime.fromisoformat(data["reference_time"]).replace(tzinfo=tz)
    return data, now


def raw_pipeline(cmd, members, now):
    """What the board would get if the parser output were trusted without validation."""
    out = []
    for t in cmd["candidate"]["tasks"]:
        assignee = None
        if t.get("assignee_name"):
            mm = match_member(t["assignee_name"], members)
            assignee = mm.member_ids[0] if mm.member_ids else "external:" + t["assignee_name"]
        due = t.get("due_date") or (parse_due(t.get("due_text"), now).due or None)
        out.append({
            "title": t["title"],
            "assignee": assignee,
            "due": due.isoformat() if hasattr(due, "isoformat") else due,
            "priority": t.get("priority") or "medium",
        })
    return out


def _overlap(a: str, b: str) -> float:
    sa, sb = set(content_stems(a)), set(content_stems(b))
    return len(sa & sb) / len(sa | sb) if sa | sb else 0.0


def align(gold, out):
    """Greedy title alignment; returns list of (gold_index|None, out_index|None)."""
    pairs, used = [], set()
    for gi, g in enumerate(gold):
        best, bj = 0.0, None
        for oj, o in enumerate(out):
            if oj not in used and (ov := _overlap(g["title"], o["title"])) > best:
                best, bj = ov, oj
        if bj is not None and best >= 0.34:
            used.add(bj)
            pairs.append((gi, bj))
        else:
            pairs.append((gi, None))
    pairs += [(None, oj) for oj in range(len(out)) if oj not in used]
    return pairs


def score(commands, outputs):
    c = {f: {"tp": 0, "fp": 0, "fn": 0} for f in ("task", *FIELDS)}
    for cmd, out in zip(commands, outputs):
        for gi, oj in align(cmd["gold"], out):
            g = cmd["gold"][gi] if gi is not None else None
            o = out[oj] if oj is not None else None
            c["task"]["tp" if g and o else ("fn" if g else "fp")] += 1
            for f in FIELDS:
                gv, ov = (g or {}).get(f), (o or {}).get(f)
                if gv is not None and ov == gv:
                    c[f]["tp"] += 1
                    continue
                if gv is not None:
                    c[f]["fn"] += 1
                if ov is not None:
                    c[f]["fp"] += 1
    res = {}
    for f, v in c.items():
        denom = 2 * v["tp"] + v["fp"] + v["fn"]
        res[f] = {**v, "f1": round(2 * v["tp"] / denom, 3) if denom else 1.0}
    return res


def invented(commands, outputs):
    """Values on the board that the user did not say (wrong or made-up), and made-up tasks."""
    n = {"assignee": 0, "due": 0, "task": 0}
    for cmd, out in zip(commands, outputs):
        for gi, oj in align(cmd["gold"], out):
            if oj is None:
                continue
            o = out[oj]
            if gi is None:
                n["task"] += 1
                n["assignee"] += o["assignee"] is not None
                n["due"] += o["due"] is not None
                continue
            g = cmd["gold"][gi]
            n["assignee"] += o["assignee"] is not None and o["assignee"] != g["assignee"]
            n["due"] += o["due"] is not None and o["due"] != g["due"]
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-scope", action="store_true", help="validator v1, without the scope rule")
    args = ap.parse_args(argv)
    scope = not args.no_scope
    data, now = load()
    base_members = data["members"]
    commands = data["commands"]

    baseline_out, raw_out, val_out, per_cmd, err_rows = [], [], [], [], []
    t0 = time.perf_counter()
    validated = []
    for cmd in commands:
        members = members_from(base_members + cmd.get("extra_members", []))
        validated.append(validate(cmd["transcript"], members, cmd["candidate"], now, scope_check=scope))
    elapsed = time.perf_counter() - t0

    false_rejections = []
    for cmd, v in zip(commands, validated):
        members = members_from(base_members + cmd.get("extra_members", []))
        b = [{"title": t["title"], "assignee": t["assignee_id"], "due": t["due"], "priority": t["priority"]}
             for t in baseline_extract(cmd["transcript"], members, now)]
        r = raw_pipeline(cmd, members, now)
        vo = [{"title": d.title, "assignee": d.assignee_id, "due": d.due, "priority": d.priority}
              for d in v["drafts"] if not d.unsupported]
        baseline_out.append(b)
        raw_out.append(r)
        val_out.append(vo)

        # Injected errors: still present after validation?
        for e in cmd["injected"]:
            d, rv = v["drafts"][e["task"]], r[e["task"]]
            if e["field"] == "task":
                caught = d.unsupported
            elif e["field"] == "assignee":
                caught = d.assignee_id != rv["assignee"]
            else:
                caught = getattr(d, e["field"]) != rv[e["field"]]
            err_rows.append({"command": cmd["id"], "task": e["task"], "field": e["field"],
                             "type": e["type"], "caught": bool(caught)})

        # False rejections: a correct raw value that the validator removed or changed.
        for gi, oj in align(cmd["gold"], r):
            if gi is None or oj is None:
                continue
            g, rv, d = cmd["gold"][gi], r[oj], v["drafts"][oj]
            got = {"assignee": d.assignee_id, "due": d.due, "priority": d.priority}
            if d.unsupported:
                false_rejections.append({"command": cmd["id"], "field": "task", "value": rv["title"]})
                continue
            for f in FIELDS:
                if g[f] is not None and rv[f] == g[f] and got[f] != g[f]:
                    false_rejections.append({"command": cmd["id"], "field": f, "value": rv[f]})

        per_cmd.append({
            "id": cmd["id"], "lang": cmd["lang"], "transcript": cmd["transcript"],
            "drafts": [{"title": d.title, "assignee": d.assignee_id, "due": d.due, "priority": d.priority,
                        "unsupported": d.unsupported, "questions": d.questions, "dropped": d.dropped}
                       for d in v["drafts"]],
            "no_tasks": v["no_tasks"],
        })

    # Clarification coverage: gold tasks that expect a question got one.
    q_expected = q_got = 0
    for cmd, pc in zip(commands, per_cmd):
        sel = [d for d in pc["drafts"] if not d["unsupported"]]
        for gi, oj in align(cmd["gold"], sel):
            if gi is None:
                continue
            for f in cmd["gold"][gi].get("expect_questions", []):
                q_expected += 1
                if oj is not None and any(q["field"] == f for q in sel[oj]["questions"]):
                    q_got += 1

    inv_raw, inv_val, inv_base = invented(commands, raw_out), invented(commands, val_out), invented(commands, baseline_out)
    s_base, s_raw, s_val = score(commands, baseline_out), score(commands, raw_out), score(commands, val_out)
    n_errors = len(err_rows)
    n_caught = sum(r["caught"] for r in err_rows)
    criteria = {
        "P1_invented_after_validation": {"value": inv_val, "pass": sum(inv_val.values()) == 0},
        "P2_false_rejections": {"value": len(false_rejections), "pass": len(false_rejections) <= 1},
        "P4_f1_not_below_baseline": {
            "value": {f: [s_val[f]["f1"], s_base[f]["f1"]] for f in ("assignee", "due")},
            "pass": all(s_val[f]["f1"] >= s_base[f]["f1"] for f in ("assignee", "due")),
        },
        "P5_time_10_commands_s": {"value": round(elapsed, 4), "pass": elapsed < 1.0},
    }

    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                                cwd=HERE).stdout.strip()
    except OSError:
        commit = "unknown"
    result = {
        "run_at": datetime.now().isoformat(timespec="seconds"),
        "validator": "v2 (scope rule)" if scope else "v1 (no scope rule)",
        "dataset": data["version"], "commands": len(commands),
        "gold_tasks": sum(len(c["gold"]) for c in commands),
        "python": platform.python_version(), "machine": platform.machine(), "commit": commit,
        "injected_errors": n_errors, "caught": n_caught, "errors": err_rows,
        "invented": {"baseline": inv_base, "raw_parser": inv_raw, "validated": inv_val},
        "f1": {"baseline": s_base, "raw_parser": s_raw, "validated": s_val},
        "false_rejections": false_rejections,
        "clarification": {"expected": q_expected, "asked": q_got},
        "criteria": criteria, "per_command": per_cmd,
    }
    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    name = "poc_results.json" if scope else "poc_results_v1_no_scope.json"
    (out_dir / name).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Validator {result['validator']} | {len(commands)} commands, {result['gold_tasks']} gold tasks | "
          f"commit {commit} | Python {result['python']} {result['machine']}")
    print(f"Injected errors caught: {n_caught}/{n_errors}")
    for r in err_rows:
        if not r["caught"]:
            print(f"  NOT caught: {r['command']} task {r['task']} {r['field']} ({r['type']})")
    print("\nInvented values on the board (assignee / deadline / task):")
    for k, v in result["invented"].items():
        print(f"  {k:<11} {v['assignee']} / {v['due']} / {v['task']}")
    print("\nField F1 (TP/FP/FN):")
    print(f"  {'field':<9}" + "".join(f"{k:>22}" for k in ("baseline", "raw_parser", "validated")))
    for f in ("task", *FIELDS):
        row = "".join(
            f"{s[f]['f1']:>8.3f} ({s[f]['tp']}/{s[f]['fp']}/{s[f]['fn']})".rjust(22) for s in (s_base, s_raw, s_val)
        )
        print(f"  {f:<9}{row}")
    print(f"\nFalse rejections: {len(false_rejections)} {false_rejections}")
    print(f"Clarification questions asked where expected: {q_got}/{q_expected}")
    print(f"Time to validate {len(commands)} commands: {elapsed * 1000:.1f} ms")
    print("\nCriteria:")
    for k, v in criteria.items():
        print(f"  {k:<30} {'PASS' if v['pass'] else 'FAIL'}  {v['value']}")
    print(f"\nWritten: results/{name}")
    return 0 if all(v["pass"] for v in criteria.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
