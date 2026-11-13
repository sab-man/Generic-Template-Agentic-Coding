#!/usr/bin/env python3
"""Repository-level checks run by CI on every pull request (the plan gates are in gate.py).

    python3 tools/ci.py rules                 # durable rules (docs/specs/**/rules.md) <-> tests
    python3 tools/ci.py guard --base <ref>    # weakened tests, control files, file size
    python3 tools/ci.py plans --base <ref>    # gates of every plan the change touches
    python3 tools/ci.py verify [--no-install] # install, lint, type-check, build, tests from .ai/project.md

rules   Every rule `### R-<SCOPE>-<nnn> — <title>` with `verify: test` (the default) must be cited by
        at least one test file; a test citing an unknown rule fails. `verify: human` rules are listed,
        not checked: they rely on review. `status: planned` rules (agreed, for a later plan) are
        listed and not required to have a test yet; the plan that delivers one removes the line.
        Agent worktrees (`.claude/worktrees/`) are ignored.
guard   Fails when a test file is deleted or a skip marker is added, unless the PR carries the label
        `agentic:tests-reviewed` (CI sets AGENTIC_TESTS_REVIEWED=true). Warns on changes to the files that
        steer or check the agents (CODEOWNERS review) and on touched files above the size alert.
verify  Runs the commands of the `## Commands` table of .ai/project.md: install, lint, type-check /
        compile, build, unit tests. A command left as a placeholder, `—`, or marked `(if configured)`
        is skipped with a warning; a missing unit-test command fails. In the template repository itself
        (charter not filled), it runs the tool tests. Works on any CI (GitHub, GitLab…) and locally.
Exit code 0 when the check passes, 1 otherwise.
"""
from __future__ import annotations

import argparse
import fnmatch
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULE_HEAD = re.compile(r"^###\s+(R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3})\b", re.M)
RULE_REF = re.compile(r"\bR-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}\b")
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|e2e)/|\.(test|spec)\.[cm]?[jt]sx?$|(Test|Tests|IT)\.(java|kt)$|(^|/)test_[^/]+\.py$")
SKIP_MARKER = re.compile(r"@Disabled|@Ignore\b|\b(it|test|describe)\.(skip|only)\(|\bx(it|describe|test)\(|pytest\.mark\.skip")
SKIP_DIRS = {".git", "node_modules", "target", "dist", "build", ".ai", "docs", "graphify-out", ".venv", "coverage", "worktrees"}
CONTROL = ("tools/", ".github/", ".gitlab/", ".gitlab-ci.yml", ".ai/", "AGENTS.md", "CLAUDE.md", "docs/specs/", "docs/adr/")
VERIFY_STEPS = ("install", "lint", "type-check / compile", "build", "unit tests")
SIZE_TARGET, SIZE_ALERT = 300, 500
SIZE_EXEMPT = ["*.md", "*.json", "*.yaml", "*.yml", "*.lock", "*.svg", "*.snap", "*.csv", "*.xml", "*lock.json",
               "*/generated/*", "*/migration*/*", "*/db/changelog/*", "public/locales/*"]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def changed(base: str) -> list[tuple[str, str]]:
    """(status, path) of every file the change touches, against the merge base."""
    out = git("diff", "--name-status", "--no-renames", f"{base}...HEAD")
    return [(line.split("\t")[0][0], line.split("\t")[-1]) for line in out.splitlines() if line]


def section_globs(name: str) -> list[str]:
    """Backticked globs listed under `## <name>` in .ai/project.md."""
    text = (ROOT / ".ai/project.md").read_text()
    match = re.search(rf"^## {name}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return re.findall(r"`([^`]+)`", match.group(1)) if match else []


# ---------------------------------------------------------------- rules

def rules() -> int:
    defined: dict[str, tuple[str, str]] = {}
    failed = 0
    for path in sorted((ROOT / "docs/specs").rglob("rules.md")):
        text = path.read_text()
        heads = list(RULE_HEAD.finditer(text))
        for i, head in enumerate(heads):
            body = text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
            mode = "human" if re.search(r"^\s*-?\s*verify:\s*human", body, re.M) else "test"
            if re.search(r"^\s*-?\s*status:\s*planned\b", body, re.M):
                mode = "planned"
            if head.group(1) in defined:
                print(f"FAIL {head.group(1)} defined twice ({defined[head.group(1)][0]} and {path.relative_to(ROOT)})")
                failed += 1
            defined[head.group(1)] = (str(path.relative_to(ROOT)), mode)

    cited: dict[str, list[str]] = {}
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file() or SKIP_DIRS & set(rel.split("/")) or not TEST_FILE.search(rel):
            continue
        try:
            for ref in set(RULE_REF.findall(path.read_text(errors="ignore"))):
                cited.setdefault(ref, []).append(rel)
        except OSError:
            continue

    for rule, (where, mode) in sorted(defined.items()):
        if mode == "human":
            print(f"HUMAN {rule} ({where}) — checked in review, not by tests")
        elif mode == "planned":
            print(f"PLANNED {rule} ({where}) — "
                  + (f"already cited by {', '.join(sorted(cited[rule])[:3])}" if rule in cited else "no test required yet"))
        elif rule in cited:
            print(f"PASS {rule} — {', '.join(sorted(cited[rule])[:3])}")
        else:
            print(f"FAIL {rule} ({where}) has no test citing it")
            failed += 1
    for rule in sorted(set(cited) - set(defined)):
        print(f"FAIL {rule} cited by {', '.join(cited[rule])} but defined in no docs/specs/**/rules.md")
        failed += 1
    print(f"rules: {len(defined)} defined, {failed} failure(s)")
    return 1 if failed else 0


# ---------------------------------------------------------------- guard

def guard(base: str) -> int:
    files = changed(base)
    reviewed = os.environ.get("AGENTIC_TESTS_REVIEWED", "").lower() == "true"
    weakened = [f"deleted {p}" for s, p in files if s == "D" and TEST_FILE.search(p)]
    for status, path in files:
        if status != "D" and TEST_FILE.search(path):
            added = [l[1:] for l in git("diff", "-U0", f"{base}...HEAD", "--", path).splitlines()
                     if l.startswith("+") and not l.startswith("+++")]
            weakened += [f"skip marker in {path}: {l.strip()[:80]}" for l in added if SKIP_MARKER.search(l)]
    for item in weakened:
        print(f"{'::notice::' if reviewed else '::error::'}tests weakened — {item}")

    control = sorted({p for _, p in files if p.startswith(CONTROL)})
    if control:
        print("::warning::files that steer or check the agents changed — code-owner review required: " + ", ".join(control))

    exempt = SIZE_EXEMPT + section_globs("Size exceptions")
    for status, path in files:
        file = ROOT / path
        if status == "D" or not file.is_file() or any(fnmatch.fnmatch(path, g) for g in exempt):
            continue
        try:
            lines = sum(1 for _ in file.open(errors="ignore"))
        except OSError:
            continue
        if lines > SIZE_ALERT:
            print(f"::warning file={path}::{lines} lines (alert {SIZE_ALERT}, target {SIZE_TARGET}) — "
                  "one responsibility per file? split it or list it under '## Size exceptions' in .ai/project.md with a reason")

    if weakened and not reviewed:
        print("Tests were deleted or skipped. If that is intended, a reviewer adds the label 'agentic:tests-reviewed'.")
        return 1
    print(f"guard: {len(files)} files checked")
    return 0


# ---------------------------------------------------------------- plans

def plans(base: str) -> int:
    folders = sorted({"/".join(p.split("/")[:3]) for _, p in changed(base)
                      if p.startswith("docs/plans/") and p.count("/") >= 3})
    status = 0
    for folder in folders:
        if not (ROOT / folder).is_dir():
            continue
        print(f"::group::{folder}", flush=True)
        status |= subprocess.run([sys.executable, str(ROOT / "tools/gate.py"), folder, "--stage", "auto"], cwd=ROOT).returncode
        print("::endgroup::")
    print(f"plans: {len(folders)} touched")
    return 1 if status else 0


# ---------------------------------------------------------------- verify

def project_command(text: str, purpose: str) -> str:
    """The command of one row of the `## Commands` table, or '' when unset."""
    match = re.search(rf"^\|\s*{re.escape(purpose)}\s*\|\s*(.+?)\s*\|\s*$", text, re.M)
    command = match.group(1).strip() if match else ""
    if not command or "{{" in command or command in ("—", "-", "n/a") or "(if configured)" in command:
        return ""
    return command.strip("`")


def verify(install: bool = True) -> int:
    text = (ROOT / ".ai/project.md").read_text()
    if "{{PROJECT_NAME}}" in text:  # the template itself, not a project made from it: test its tools
        print("verify: template repository — running the tool tests")
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tools/tests"], cwd=ROOT).returncode
    if not project_command(text, "unit tests"):
        print("::error::unit tests: no command in .ai/project.md — CI would prove nothing; fill the Commands table")
        return 1
    status = 0
    for purpose in VERIFY_STEPS:
        if purpose == "install" and not install:
            continue
        command = project_command(text, purpose)
        if not command:
            print(f"::warning::{purpose}: no command in .ai/project.md — not run")
            continue
        print(f"::group::{purpose}: {command}")
        status |= subprocess.run(command, shell=True, cwd=ROOT).returncode
        print("::endgroup::")
    return 1 if status else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("check", choices=["rules", "guard", "plans", "verify"])
    parser.add_argument("--base", default="origin/main", help="base ref of the change (guard, plans)")
    parser.add_argument("--no-install", action="store_true", help="verify: skip the install command")
    args = parser.parse_args()
    if args.check == "rules":
        return rules()
    if args.check == "verify":
        return verify(install=not args.no_install)
    return guard(args.base) if args.check == "guard" else plans(args.base)


if __name__ == "__main__":
    sys.exit(main())
