#!/usr/bin/env python3
"""Bring the template changes into an existing project.

    python3 tools/upgrade.py /path/to/project            # apply every step, then regenerate
    python3 tools/upgrade.py /path/to/project --dry-run  # only check that the patches fit
    python3 tools/upgrade.py /path/to/project --list     # the steps

Run it from an up to date, full clone of the template (`git pull`). Each STEP replays, file by file, the
template commits BASE..HEAD of one change as git patches on the project; then the project's
`python3 tools/agents_sync.py` regenerates the tool files. Nothing is committed.

A file the project already has is never overwritten: a patch that does not fit (the project changed that part
of the file) is reported and skipped, and you merge it by hand; a patch already applied is recognised and
skipped, so the script can be run again. `.ai/plugins.yaml` is left alone if it exists (it holds your choices).
Review the result like any change to `tools/` (code owners) before committing.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent
# One entry per template change: (name, BASE, HEAD, files). BASE..HEAD are template commits; the template
# changelog stays in the template, so it is never in `files`. Add a step for each change worth upgrading.
STEPS = [
    ("plugins (1.5.0): Claude Code plugins, security-guidance", "6ced4e7", "a84d9bb",
     [".ai/plugins.yaml", ".ai/README.md", "tools/agents_sync.py", "AGENTS.md"]),
    ("upgrade (1.6.0): /flow-upgrade command", "a84d9bb", "f5d2474",
     [".ai/commands/flow-upgrade.md", "AGENTS.md"]),
    ("mockups (1.7.0): screen mockups in the spec, covered by the approval hash", "f5d2474", "311d4f6",
     ["tools/gate.py", ".ai/skills/flow-mockup/SKILL.md", ".ai/skills/flow-spec/SKILL.md",
      ".ai/workflow/templates/spec.md", ".ai/workflow/templates/plan.md", ".ai/workflow/lifecycle.md",
      ".ai/agents/flow-planner.md", ".ai/agents/flow-ui.md", ".ai/agents/flow-qa.md",
      ".ai/agents/flow-reviewer.md"]),
    ("mockups fix (1.7.1): symlinks under mockups/ are refused", "311d4f6", "ba85282", ["tools/gate.py"]),
    ("worktree hygiene (1.8.0): finished worktrees removed, doctor checks", "fa126f7", "f7b295d",
     [".ai/agents/flow-lead.md", ".ai/workflow/lifecycle.md", "tools/doctor.py"]),
    ("effort (1.9.0): effort per category, Codex agents, Opus and Sonnet 5.6", "369a56b", "c4c7aeb",
     [".ai/llm.yaml", ".ai/README.md", "AGENTS.md", "tools/effort.py", "tools/codex_files.py",
      "tools/agents_sync.py", "tools/doctor.py", "tools/discover.py"]),
    ("tool tests (1.9.0): the tests of all the steps above", "6ced4e7", "c4c7aeb", ["tools/tests/test_tools.py"]),
    ("disk hygiene (1.10.0): clean.py removes finished worktrees and Docker leftovers, doctor checks", "898ee93", "15261f8",
     ["tools/clean.py", "tools/doctor.py", "tools/tests/test_clean.py", ".ai/agents/flow-lead.md",
      ".ai/commands/flow-run.md", ".ai/commands/flow-close.md", ".ai/workflow/lifecycle.md", "AGENTS.md"]),
]
KEEP_IF_EXISTS = {".ai/plugins.yaml"}


def git(cwd: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=check)


def apply_step(project: Path, base: str, head: str, files: list[str], dry_run: bool) -> tuple[list, list]:
    applied, skipped = [], []
    for path in files:
        if path in KEEP_IF_EXISTS and (project / path).exists():
            skipped.append((path, "already exists, left unchanged"))
            continue
        patch = git(TEMPLATE, "diff", "--binary", base, head, "--", path, check=True).stdout
        if not patch.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".patch", delete=False) as handle:
            handle.write(patch)
        patch_file = Path(handle.name)
        try:
            fit = git(project, "apply", "--check", str(patch_file))
            if fit.returncode != 0 and git(project, "apply", "--reverse", "--check", str(patch_file)).returncode == 0:
                skipped.append((path, "already applied"))
            elif fit.returncode != 0:
                skipped.append((path, "does not fit — merge by hand: " + fit.stderr.strip().splitlines()[0]))
            elif dry_run or git(project, "apply", str(patch_file)).returncode == 0:
                applied.append(path)
            else:
                skipped.append((path, "git apply failed"))
        finally:
            patch_file.unlink(missing_ok=True)
    return applied, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", type=Path, nargs="?", help="root of the existing project (a git repository)")
    parser.add_argument("--dry-run", action="store_true", help="check the patches, change nothing")
    parser.add_argument("--no-sync", action="store_true", help="do not run agents_sync.py afterwards")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()
    if args.list:
        for name, base, head, files in STEPS:
            print(f"{name}  [{base}..{head}]  {', '.join(files)}")
        return 0
    if not args.project:
        parser.error("give the project to upgrade")
    project = args.project.resolve()

    if project == TEMPLATE:
        sys.exit("upgrade: give the project to upgrade, not the template itself")
    if git(project, "rev-parse", "--show-toplevel").returncode != 0 or not (project / ".ai").is_dir():
        sys.exit(f"upgrade: {project} is not a git repository using the template (.ai/ missing)")

    verb = "would apply" if args.dry_run else "applied"
    broken = False
    for name, base, head, files in STEPS:
        if git(TEMPLATE, "cat-file", "-e", f"{head}^{{commit}}").returncode != 0:
            sys.exit(f"upgrade: commits {base}..{head} not found: run it from an up to date, full clone of the template")
        print(f"== {name}")
        applied, skipped = apply_step(project, base, head, files, args.dry_run)
        for path in applied:
            print(f"  {verb}: {path}")
        for path, why in skipped:
            print(f"  skipped: {path} ({why})")
        broken |= any(why.startswith(("does not fit", "git apply failed")) for _, why in skipped)

    if broken:
        print("Some patches did not fit: merge them by hand, then run `python3 tools/agents_sync.py` in the project.")
        return 1
    if args.dry_run or args.no_sync:
        return 0
    sync = subprocess.run([sys.executable, "tools/agents_sync.py"], cwd=project)
    print(git(project, "status", "--short").stdout, end="")
    print("Review the diff (tools/ needs your code owners), then commit.")
    return sync.returncode


if __name__ == "__main__":
    sys.exit(main())
