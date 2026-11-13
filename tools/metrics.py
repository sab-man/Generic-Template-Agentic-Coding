#!/usr/bin/env python3
"""Measure the agentic work of a repository from its plan folders (see docs/METRICS.md).

    python3 tools/metrics.py                      # one line per plan + totals per track (Markdown)
    python3 tools/metrics.py --since 2026-11-01   # plans dated from that day (folder name YYYY-MM-DD-…)
    python3 tools/metrics.py --json | --csv       # raw rows, for a spreadsheet or a dashboard
    python3 tools/metrics.py docs/plans/<plan>    # one plan only

Derived from the files and git (no input needed): track, status, tasks, categories, agents, parallel
waves, extra files, evidence files, commits, approval date, lead time (plan approval → last task
commit), resumes, handoffs, pauses, escaped defects (later plans whose front-matter says
`fixes: <this plan>`). Read from `metrics.yaml` (filled during the work and at close): rejects,
retries, fallbacks, amendments, human interventions and minutes, corrections after review, cost, outcome.

Indicators (totals): accepted rate, first-pass review rate (no review reject), rework per task
(retries + rejects), human minutes and cost per accepted task, median lead time, escaped defects.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402

ROOT = gate.ROOT
PLANS = ROOT / "docs/plans"
AGENT = re.compile(r"agent:\s*`?([\w-]+)`?")


def load_yaml(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        import yaml
        return yaml.safe_load(path.read_text()) or {}
    except Exception as error:  # noqa: BLE001 — a broken file must not hide the other plans
        print(f"warning: {path}: {error}", file=sys.stderr)
        return {}


def git_date(*args: str) -> datetime.date | None:
    result = subprocess.run(["git", "log", "-1", "--format=%cs", *args], cwd=ROOT, capture_output=True, text=True)
    out = result.stdout.strip() if result.returncode == 0 else ""
    return datetime.date.fromisoformat(out) if out else None


def iso(value: str | None) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def number(value) -> float | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def plan_row(folder: Path) -> dict:
    plan = gate.Plan(folder)
    meta, m = plan.meta, load_yaml(folder / "metrics.yaml")
    rejects, human, cost = m.get("rejects") or {}, m.get("human") or {}, m.get("cost") or {}
    learnings = (folder / "learnings.md").read_text() if (folder / "learnings.md").is_file() else ""
    headers = [line for line in plan.plan_text.splitlines() if gate.TASK.match(line)]
    agents = sorted({a for line in headers for a in AGENT.findall(line)})
    commits = sorted({c for t in plan.tasks for c in t.commits})
    last_commit = max(filter(None, (git_date(c) for c in commits)), default=None)
    approved = iso(meta.get("approved_at"))
    categories: dict[str, int] = {}
    for task in plan.tasks:
        categories[task.category or "none"] = categories.get(task.category or "none", 0) + 1
    tasks = len(plan.tasks)
    rework = sum(number(v) or 0 for v in rejects.values()) + (number(m.get("retries")) or 0)
    return {
        "plan": folder.name,
        "date": folder.name[:10],
        "track": plan.track,
        "status": meta.get("status", "missing"),
        "outcome": m.get("outcome") or "",
        "fixes": meta.get("fixes", ""),
        "tasks": tasks,
        "tasks_done": sum(t.done for t in plan.tasks),
        "categories": ", ".join(f"{k}:{v}" for k, v in sorted(categories.items())),
        "agents": ", ".join(agents),
        "parallel_waves": sum(1 for w in plan.waves().values() if len(w) > 1),
        "extra_files": sum(len(t.extra) for t in plan.tasks),
        "evidence_files": len(list((folder / "evidence").glob("*.md"))) if (folder / "evidence").is_dir() else 0,
        "commits": len(commits),
        "approved_at": approved.isoformat() if approved else "",
        "lead_time_days": (last_commit - approved).days if approved and last_commit else None,
        "resumes": len(re.findall(r"^RESUMED\b", learnings, re.M)),
        "handoffs": len(re.findall(r"^HANDOFF\b", learnings, re.M)),
        "paused": learnings.lstrip().startswith("PAUSED:"),
        "rejects_plan_critic": number(rejects.get("plan_critic")) or 0,
        "rejects_qa": number(rejects.get("qa")) or 0,
        "rejects_review": number(rejects.get("review")) or 0,
        "retries": number(m.get("retries")) or 0,
        "fallbacks": number(m.get("fallbacks")) or 0,
        "amendments": number(m.get("amendments")) or 0,
        "rework_per_task": round(rework / tasks, 2) if tasks else None,
        "human_interventions": number(human.get("interventions")) or 0,
        "human_minutes": number(human.get("minutes")),
        "corrections_after_review": number(human.get("corrections_after_review")) or 0,
        "cost_usd": number(cost.get("usd")),
        "tokens": number(cost.get("tokens")),
        "tools": ", ".join(m.get("tools") or []),
        "has_metrics": bool(m),
    }


def rows_for(paths: list[Path], since: str | None) -> list[dict]:
    if not paths and PLANS.is_dir():
        paths = sorted(p for p in PLANS.iterdir() if p.is_dir())
    folders = paths
    rows = [plan_row(f) for f in folders if (f / "plan.md").is_file()]
    if since:
        rows = [r for r in rows if r["date"] >= since]
    escaped: dict[str, int] = {}
    for row in rows:
        if row["fixes"]:
            target = Path(row["fixes"]).name
            escaped[target] = escaped.get(target, 0) + 1
    for row in rows:
        row["escaped_defects"] = escaped.get(row["plan"], 0)
    return rows


def ratio(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f} %" if whole else "—"


def summary(rows: list[dict]) -> list[tuple[str, str]]:
    closed = [r for r in rows if r["outcome"]]
    accepted = [r for r in closed if r["outcome"] == "accepted"]
    reviewed = [r for r in rows if r["status"] == "done" or r["outcome"]]
    minutes = [r["human_minutes"] for r in accepted if r["human_minutes"] is not None]
    costs = [r["cost_usd"] for r in accepted if r["cost_usd"] is not None]
    accepted_tasks = sum(r["tasks"] or 1 for r in accepted)
    leads = [r["lead_time_days"] for r in rows if r["lead_time_days"] is not None]
    rework = [r["rework_per_task"] for r in rows if r["rework_per_task"] is not None]
    return [
        ("plans (closed / all)", f"{len(closed)} / {len(rows)}"),
        ("accepted rate", ratio(len(accepted), len(closed))),
        ("first-pass review (no review reject)", ratio(sum(r["rejects_review"] == 0 for r in reviewed), len(reviewed))),
        ("rework per task (median)", f"{statistics.median(rework):.2f}" if rework else "—"),
        ("human minutes per accepted task", f"{sum(minutes) / accepted_tasks:.0f}" if minutes and accepted_tasks else "—"),
        ("cost per accepted task (USD)", f"{sum(costs) / accepted_tasks:.2f}" if costs and accepted_tasks else "—"),
        ("lead time, approval → last commit (median days)", f"{statistics.median(leads):g}" if leads else "—"),
        ("escaped defects (fix plans pointing back)", str(sum(r["escaped_defects"] for r in rows))),
        ("plans without metrics.yaml", str(sum(not r["has_metrics"] for r in rows))),
    ]


def markdown(rows: list[dict]) -> str:
    cols = ["plan", "track", "outcome", "tasks", "parallel_waves", "rejects_review", "retries",
            "human_minutes", "cost_usd", "lead_time_days", "escaped_defects"]
    show = lambda v: "—" if v is None or v == "" else str(v)  # noqa: E731
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(show(r[c]) for c in cols) + " |" for r in rows]
    out = "\n".join(lines) + "\n"
    for track in ("all", *gate.TRACKS):
        subset = rows if track == "all" else [r for r in rows if r["track"] == track]
        if subset and (track == "all" or len({r["track"] for r in rows}) > 1):
            out += f"\n**{track}**\n\n| indicator | value |\n|---|---|\n"
            out += "\n".join(f"| {k} | {v} |" for k, v in summary(subset)) + "\n"
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plans", nargs="*", type=Path)
    parser.add_argument("--since", help="YYYY-MM-DD: plans whose folder date is on or after")
    fmt = parser.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true")
    fmt.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    rows = rows_for([p.resolve() for p in args.plans], args.since)
    if args.json:
        print(json.dumps({"plans": rows, "summary": dict(summary(rows))}, indent=2, default=str))
    elif args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]) if rows else ["plan"])
        writer.writeheader()
        writer.writerows(rows)
    elif not rows:
        print("no plan under docs/plans/ yet")
    else:
        print(markdown(rows), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
