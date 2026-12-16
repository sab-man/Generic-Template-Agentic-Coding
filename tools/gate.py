#!/usr/bin/env python3
"""Check the gates of a plan folder (see .ai/workflow/gates.md), and record approvals.

    python3 tools/gate.py docs/plans/<plan> --stage spec|plan|run|final|close|auto [--quiet]
    python3 tools/gate.py approve docs/plans/<plan> spec|plan      # the developer, in a terminal

Stages:  spec  = G1            plan  = G1 G2 G3          run = G4 G5
         final = G1–G6         close = G1–G6 G8          auto = from plan.md status (CI)
`auto` fails on a draft plan: a PR cannot merge work whose plan was never approved.

Track (`track:` in plan.md front-matter; `short_path: true` = short; missing = sensitive):
  short      no spec, no plan review, one review pass (reviews/final.md), no REX
  normal     acceptance criteria in plan.md (or an approved spec.md), plan review on request,
             one review pass (reviews/final.md), REX optional
  sensitive  approved spec.md, plan review, F1–F4, REX

Approval = `approve` writes the hash of the material sections (rules, criteria, ADR impact,
Must NOT, mockups, tasks, track) and of every file under `<plan>/mockups/`. G1/G3 recompute it: a material change after approval invalidates it,
an edit elsewhere (typo in the intent, task ticks, Done lines) does not. A heading may carry a
suffix (`## Must NOT (guardrails)` is the `Must NOT` section). A material section that still holds
a template placeholder (`<state>`, `<path>`, `R-<SCOPE>-<nnn>`…) cannot be approved and fails G1/G3.
`## Mockups` says `Mockups: yes` when the developer validated screen mockups: they are then part of the
spec — G1 needs the files, a screen id (S1…) and no unresolved `[CONFLICT: …]` (a mockup that contradicts a
criterion is reported there and waits for the developer's decision). G8 (close) also needs `metrics.yaml` with an `outcome` (see docs/METRICS.md).

    python3 tools/gate.py hash docs/plans/<plan> spec|plan        # print the material hash

The plan-critic ends reviews/plan-critic.md with `PLAN-HASH: <that hash>`: G2 then fails when the
plan changed after the review. A review without that line still passes (older reviews), flagged.
Exit code 0 when every gate of the stage passes, 1 otherwise.
"""
from __future__ import annotations

import argparse
import datetime
import fnmatch
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLM = ROOT / ".ai/llm.yaml"
TRACKS = ("short", "normal", "sensitive")
OUTCOMES = ("accepted", "partially-accepted", "abandoned")
TASK = re.compile(r"^\s*- \[( |x|X)\] \*\*(T\d+|F\d)\b(.*)$")
CATEGORY = re.compile(r"category:\s*([\w-]+)")
WAVE = re.compile(r"^###\s+Wave\s+(\d+)", re.I)
SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
RECORD = re.compile(r"^\s*- (Done|Extra files):")       # written during execution, outside the approval
MATERIAL = {
    "spec.md": ("Business rules", "Data", "Acceptance criteria", "Durable rules", "Mockups"),
    "plan.md": ("Acceptance criteria", "ADR impact", "Must NOT", "Durable rules", "Mockups", "Tasks"),
}
MOCKUPS_YES = re.compile(r"^\s*(?:[-*]\s*)?Mockups?:\s*yes\b", re.I | re.M)
SCREEN_ID = re.compile(r"\bS\d+\b")
# A template placeholder: `<word …>` not glued to an identifier (so `List<String>` and `a < b` pass).
PLACEHOLDER = re.compile(r"(?<![\w<])<(?!/|!|(?:br|hr|b|i|em|strong|sub|sup|kbd|code|pre|details|summary|img|a|p|div|span)\b)[A-Za-z][^<>\n]{0,60}>")
SERIALISED = re.compile(r"migration|changelog|lock\.json$|\.lock$|lock\.yaml$", re.I)
STAGES = {
    "spec": ["G1"],
    "plan": ["G1", "G2", "G3"],
    "run": ["G4", "G5"],
    "final": ["G1", "G2", "G3", "G4", "G5", "G6"],
    "close": ["G1", "G2", "G3", "G4", "G5", "G6", "G8"],
}


def known_categories() -> set[str] | None:
    try:
        import yaml
        return set((yaml.safe_load(LLM.read_text()) or {}).get("categories", {}))
    except Exception:  # PyYAML missing or no llm.yaml: skip the category check
        return None


def front_matter(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    match = re.match(r"^---\n(.*?)\n---", path.read_text(), re.S)
    if not match:
        return {}
    pairs = (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    return {k.strip(): v.split("#", 1)[0].strip() for k, v in pairs}


def sections(text: str) -> dict[str, str]:
    """`## Heading` -> body, up to the next `## ` heading."""
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            out[name] = ""
        elif name:
            out[name] += line + "\n"
    return out


def section(found: dict[str, str], name: str, exact: bool = False) -> str:
    """Body of `## <name>`; unless `exact`, also of `## <name> (suffix)` or `## <name> — suffix`."""
    if name in found or exact:
        return found.get(name, "")
    return "".join(body for title, body in found.items() if re.match(rf"{re.escape(name)}\b", title))


def material_hash(path: Path) -> str:
    text = path.read_text()
    found = sections(text)
    parts = [f"track={front_matter(path).get('track', '')}"] if path.name == "plan.md" else []
    for name in MATERIAL[path.name]:
        for line in section(found, name).splitlines():
            line = line.strip()
            if line and not RECORD.match(line):
                parts.append(re.sub(r"^- \[[xX]\]", "- [ ]", line))
    parts += mockup_parts(path.parent / "mockups")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def mockup_parts(folder: Path) -> list[str]:
    """One line per mockup file (name + content hash, line endings ignored): a changed mockup changes the hash."""
    if not folder.is_dir():
        return []
    return [f"mockup:{f.relative_to(folder).as_posix()}:"
            + ("symlink" if f.is_symlink() else hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest())
            for f in sorted(folder.rglob("*")) if f.is_symlink() or f.is_file()]


def mockup_symlinks(folder: Path) -> list[str]:
    """Symlinks in `mockups/` (or `mockups/` itself): git records the link, not its target, so the hash
    could not cover the content — refused."""
    if not folder.is_symlink() and not folder.is_dir():
        return []
    found = [folder.name] if folder.is_symlink() else []
    return found + [f.relative_to(folder).as_posix() for f in sorted(folder.rglob("*")) if f.is_symlink()]


def mockup_problem(path: Path) -> str | None:
    """What stops a spec or plan that declares `Mockups: yes` from being approved, or None."""
    if not path.is_file():
        return None
    links = mockup_symlinks(path.parent / "mockups")
    if links:
        return f"mockups/ holds a symlink ({', '.join(links[:3])}) — the approval cannot cover its target; copy the file"
    body = section(sections(re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.S)), "Mockups")
    if not MOCKUPS_YES.search(body):
        return None
    if not mockup_parts(path.parent / "mockups"):
        return f"{path.name} says 'Mockups: yes' but {path.parent.name}/mockups/ holds no file"
    if not SCREEN_ID.search(body):
        return f"{path.name} 'Mockups' lists no screen id (S1…) — one line per screen, with its file"
    if "[CONFLICT" in body:
        return f"{path.name} has an unresolved [CONFLICT: …] between a mockup and a criterion — the developer decides"
    return None


def placeholders(path: Path, names: tuple[str, ...] | None = None) -> list[str]:
    """Template placeholders left in the material sections (HTML comments ignored)."""
    if not path.is_file():
        return []
    found = sections(re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.S))
    left = []
    for name in names or MATERIAL[path.name]:
        left += [m.group(0) for m in PLACEHOLDER.finditer(section(found, name))]
    return list(dict.fromkeys(left))


def approval(path: Path) -> tuple[bool, str]:
    meta = front_matter(path)
    if meta.get("status") not in ("approved", "done"):
        return False, f"{path.name} status is '{meta.get('status') or 'missing'}' — the developer runs `gate.py approve`"
    if not meta.get("approved_hash"):
        return False, f"{path.name} says approved but carries no approved_hash — the developer runs `gate.py approve`"
    if meta["approved_hash"] != material_hash(path):
        return False, (f"{path.name} changed after approval ({meta.get('approved_by', '?')}, {meta.get('approved_at', '?')}): "
                       "rules, criteria, ADR impact, Must NOT, mockups, tasks or track — the developer re-approves")
    return True, f"{path.name} approved by {meta.get('approved_by', '?')} on {meta.get('approved_at', '?')}"


def verdict(path: Path, word: str) -> bool:
    return path.is_file() and re.search(rf"^\s*VERDICT:\s*{word}\b", path.read_text(), re.M) is not None


def backticked(line: str) -> list[str]:
    items = re.findall(r"`([^`]+)`", line)
    if items:
        return items
    value = line.split(":", 1)[1] if ":" in line else ""
    return [v.strip() for v in value.split(",") if v.strip() and v.strip() not in ("—", "-", "none")]


def overlap(a: str, b: str) -> bool:
    a, b = a.rstrip("/"), b.rstrip("/")
    return (a == b or fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a)
            or a.startswith(b + "/") or b.startswith(a + "/"))


def git(*args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


class Task:
    def __init__(self, tid: str, done: bool, header: str, wave: str | None):
        self.id, self.done, self.wave = tid, done, wave
        self.category = (CATEGORY.search(header) or [None, None])[1]
        self.files: list[str] = []
        self.shared: list[str] = []
        self.extra: list[str] = []
        self.commits: list[str] = []
        self.last_key = ""

    def read_detail(self, line: str) -> None:
        key = line.strip()[2:].split(":", 1)[0].strip().lower() if line.strip().startswith("- ") else ""
        if not key and self.last_key in ("files", "shared", "extra files") and line.strip().startswith("`"):
            key = self.last_key       # continuation line of a long list: `a`, `b`
        else:
            self.last_key = key
        if key == "files":
            self.files += backticked(line)
        elif key == "shared":
            self.shared += backticked(line)
        elif key == "extra files":
            self.extra += backticked(line)
        elif key == "done":
            self.commits += SHA.findall(line.split("·")[0])


class Plan:
    def __init__(self, folder: Path):
        self.dir = folder
        self.spec = folder / "spec.md"
        self.plan = folder / "plan.md"
        self.meta = front_matter(self.plan)
        self.plan_text = self.plan.read_text() if self.plan.is_file() else ""
        self.track = "short" if self.meta.get("short_path", "").lower() == "true" else self.meta.get("track", "sensitive")
        self.tasks: list[Task] = []
        self.finals_listed: list[str] = []
        wave, current = None, None
        for line in self.plan_text.splitlines():
            if line.startswith("#"):
                match = WAVE.match(line)
                wave, current = (match.group(1) if match else None), None
                continue
            match = TASK.match(line)
            if match and match.group(2).startswith("T"):
                current = Task(match.group(2), match.group(1) != " ", match.group(3), wave)
                self.tasks.append(current)
            elif match:
                current = None
            elif current and line.startswith((" ", "\t")):
                current.read_detail(line)

    def waves(self) -> dict[str, list[Task]]:
        out: dict[str, list[Task]] = {}
        for task in self.tasks:
            if task.wave:
                out.setdefault(task.wave, []).append(task)
        return out

    def finals(self) -> list[str]:
        return ["F1", "F2", "F3", "F4"] if self.track == "sensitive" else ["final"]

    # ---------------------------------------------------------------- gates

    def check(self, gate: str) -> tuple[bool, str]:
        return getattr(self, "g" + gate[1:])()

    def g1(self) -> tuple[bool, str]:
        if self.track == "short":
            return True, "short track — no spec required"
        if self.track == "normal" and not self.spec.is_file():
            if "AC1" not in section(sections(self.plan_text), "Acceptance criteria"):
                return False, "plan.md has no '## Acceptance criteria' with AC1…"
            left = placeholders(self.plan, ("Acceptance criteria",))
            if left:
                return False, "acceptance criteria still hold template placeholders: " + ", ".join(left[:5])
            problem = mockup_problem(self.plan)
            if problem:
                return False, problem
            return True, "acceptance criteria in plan.md"
        if not self.spec.is_file():
            return False, "sensitive track needs spec.md"
        ok, message = approval(self.spec)
        if ok and "AC1" not in self.spec.read_text():
            return False, "spec.md has no numbered acceptance criteria (AC1…)"
        left = placeholders(self.spec)
        if ok and left:
            return False, "spec.md still holds template placeholders: " + ", ".join(left[:5])
        problem = mockup_problem(self.spec) if ok else None
        if problem:
            return False, problem
        return ok, message

    def g2(self) -> tuple[bool, str]:
        review = self.dir / "reviews/plan-critic.md"
        if self.track != "sensitive" and not review.is_file():
            return True, f"{self.track} track — plan review not requested"
        if not verdict(review, "OKAY"):
            return False, "reviews/plan-critic.md has no 'VERDICT: OKAY'"
        bound = re.search(r"^\s*PLAN-HASH:\s*([0-9a-f]{16})\b", review.read_text(), re.M)
        if not bound:
            return True, "plan-critic OKAY (not bound to a plan version — end the review with PLAN-HASH)"
        if bound.group(1) != material_hash(self.plan):
            return False, "plan.md changed after the plan-critic review — run flow-plan-critic again"
        return True, "plan-critic OKAY on this plan version"

    def g3(self) -> tuple[bool, str]:
        if self.track not in TRACKS:
            return False, f"plan.md track '{self.track}' is not one of {', '.join(TRACKS)}"
        ok, message = approval(self.plan)
        if not ok:
            return ok, message
        if self.track != "short" and not re.search(r"^## ADR impact", self.plan_text, re.M):
            return False, "plan.md has no '## ADR impact' section"
        left = placeholders(self.plan)
        if left:
            return False, "plan.md still holds template placeholders: " + ", ".join(left[:5])
        known = known_categories()
        if known is not None:
            bad = [f"{t.id}={t.category or 'none'}" for t in self.tasks if t.category not in known]
            if bad:
                return False, "tasks without a known category (" + ", ".join(sorted(known)) + "): " + ", ".join(bad)
        clashes = self.wave_clashes()
        if clashes:
            return False, "tasks of one wave are not independent — " + "; ".join(clashes)
        return True, f"{message}; {self.track} track; tasks categorised; waves independent"

    def wave_clashes(self) -> list[str]:
        clashes = []
        for wave, tasks in self.waves().items():
            for i, a in enumerate(tasks):
                for b in tasks[i + 1:]:
                    files = [f for f in a.files for g in b.files if overlap(f, g)]
                    shared = [s for s in a.shared if s.lower() in {x.lower() for x in b.shared}]
                    serial = any(SERIALISED.search(f) for f in a.files) and any(SERIALISED.search(f) for f in b.files)
                    what = files + shared + (["migrations/lockfile (serialised)"] if serial and not files else [])
                    if what:
                        clashes.append(f"wave {wave}: {a.id} and {b.id} both change {', '.join(what)} "
                                       "(move one to a later wave with 'depends on')")
        return clashes

    def g4(self) -> tuple[bool, str]:
        todo = [t.id for t in self.tasks if not t.done]
        if not self.tasks and self.track != "short":
            return False, "plan.md has no tasks (- [ ] **T1 — …**)"
        return (not todo), (f"{len(self.tasks)} tasks done" if not todo else "open tasks: " + ", ".join(todo))

    def g5(self) -> tuple[bool, str]:
        evidence = self.dir / "evidence"
        missing = [t.id for t in self.tasks
                   if not list(evidence.glob(f"{t.id}-*.md")) and not (evidence / f"{t.id}.md").is_file()]
        if not self.tasks and not list(evidence.glob("*.md")):
            missing.append("at least one evidence file")
        missing += [f"W{w}-integration (build and tests after the parallel wave)" for w, tasks in self.waves().items()
                    if len(tasks) > 1 and not list(evidence.glob(f"W{w}-*.md"))]
        if missing:
            return False, "no evidence for: " + ", ".join(missing)
        problems = self.scope_problems()
        if problems:
            return False, "scope — " + "; ".join(problems)
        return True, "evidence complete, commits within declared files"

    def scope_problems(self) -> list[str]:
        """Each task's commits touch only its declared files; no file is written by two tasks of a wave."""
        if git("rev-parse", "--git-dir") is None:
            return []
        own = (self.dir.resolve().relative_to(ROOT).as_posix() + "/") if self.dir.resolve().is_relative_to(ROOT) else ""
        problems, touched = [], {}
        for task in self.tasks:
            if not task.done:
                continue
            if not task.commits:
                problems.append(f"{task.id} has no '- Done: <commit>' line")
                continue
            for sha in task.commits:
                names = git("show", "--name-only", "--format=", sha)
                if names is None or git("merge-base", "--is-ancestor", sha, "HEAD") is None:
                    if self.meta.get("status") != "done":  # after a squash merge, old commits are gone
                        problems.append(f"{task.id}: commit {sha} is not in this branch's history")
                    continue
                for name in filter(None, names.splitlines()):
                    if name.startswith(own) or name == "docs/plans/.active":
                        continue
                    if not any(overlap(name, p) for p in task.files + task.extra):
                        problems.append(f"{task.id} changed {name}, not in its Files (add '- Extra files: `{name}` — <reason>')")
                    other = touched.setdefault((task.wave, name), task.id)
                    if task.wave and other != task.id:
                        problems.append(f"{name} changed by {other} and {task.id} in wave {task.wave}")
        return problems

    def g6(self) -> tuple[bool, str]:
        bad = [f for f in self.finals() if not verdict(self.dir / "reviews" / f"{f}.md", "APPROVE")]
        return (not bad), ("final review approved" if not bad else "no 'VERDICT: APPROVE' in reviews/ for: " + ", ".join(bad))

    def g8(self) -> tuple[bool, str]:
        if self.track == "sensitive" and not (self.dir / "rex.md").is_file():
            return False, "rex.md missing (sensitive track)"
        metrics = self.dir / "metrics.yaml"
        outcome = re.search(r"^outcome:\s*([\w-]+)", metrics.read_text(), re.M) if metrics.is_file() else None
        if not outcome or outcome.group(1) not in OUTCOMES:
            return False, "metrics.yaml has no outcome (" + " | ".join(OUTCOMES) + ") — the developer fills it at close"
        done = self.meta.get("status") == "done"
        return done, "closed" if done else "plan.md status is not 'done'"


# ---------------------------------------------------------------- approve

def approve(folder: Path, which: str) -> int:
    path = folder / f"{which}.md"
    if not path.is_file():
        print(f"{path}: not found")
        return 1
    text = path.read_text()
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        print(f"{path}: no front-matter")
        return 1
    left = placeholders(path)
    if left:
        print(f"{path}: not approved — template placeholders left in the material sections: " + ", ".join(left[:10]))
        return 1
    problem = mockup_problem(path)
    if problem:
        print(f"{path}: not approved — {problem}")
        return 1
    who = (git("config", "user.name") or "?").strip()
    status = "done" if front_matter(path).get("status") == "done" else "approved"
    record = {"approved_by": who, "approved_at": datetime.date.today().isoformat(), "approved_hash": material_hash(path)}
    lines = [line for line in match.group(1).splitlines()
             if line.split(":", 1)[0].strip() not in ("status", *record)]
    lines = [f"status: {status}", *lines, *(f"{k}: {v}" for k, v in record.items())]
    path.write_text("---\n" + "\n".join(lines) + "\n---" + text[match.end():])
    print(f"{path}: approved by {who}, hash {record['approved_hash']}")
    return 0


def auto_stage(plan: Plan) -> str | None:
    return {"done": "close", "approved": "final"}.get(plan.meta.get("status"))


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "approve":
        if len(sys.argv) != 4 or sys.argv[3] not in ("spec", "plan"):
            print("usage: gate.py approve docs/plans/<plan> spec|plan")
            return 2
        return approve(Path(sys.argv[2]), sys.argv[3])

    if len(sys.argv) > 1 and sys.argv[1] == "hash":
        if len(sys.argv) != 4 or sys.argv[3] not in ("spec", "plan"):
            print("usage: gate.py hash docs/plans/<plan> spec|plan")
            return 2
        print(material_hash(Path(sys.argv[2]) / f"{sys.argv[3]}.md"))
        return 0

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--stage", default="final", choices=[*STAGES, "auto"])
    parser.add_argument("--quiet", action="store_true", help="print failures only")
    args = parser.parse_args()

    if not args.plan.is_dir():
        print(f"{args.plan}: not a plan folder")
        return 1
    plan = Plan(args.plan)
    stage = auto_stage(plan) if args.stage == "auto" else args.stage
    if stage is None:
        print(f"FAIL {args.plan.name}: plan.md is '{plan.meta.get('status') or 'missing'}' — "
              "a PR cannot merge work whose plan is not approved")
        return 1

    failed = 0
    for gate in STAGES[stage]:
        ok, message = plan.check(gate)
        failed += not ok
        if not ok or not args.quiet:
            print(f"{'PASS' if ok else 'FAIL'} {gate} {message}")
    if not args.quiet:
        print(f"{args.plan.name}: stage '{stage}' {'passed' if not failed else f'failed ({failed})'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
