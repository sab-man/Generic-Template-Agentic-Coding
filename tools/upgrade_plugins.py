#!/usr/bin/env python3
"""Bring the Claude Code plugins feature (template 1.5.0) into an existing project.

    python3 tools/upgrade_plugins.py /path/to/project            # apply, then regenerate
    python3 tools/upgrade_plugins.py /path/to/project --dry-run  # only check that the patches fit

Run it from the template repository. It replays, file by file, the template changes of 1.5.0 (`.ai/plugins.yaml`,
the `enabledPlugins` / `env` / security-guidance rules generation in `tools/agents_sync.py`, the docs lines) as
git patches on the project, then runs the project's `python3 tools/agents_sync.py`. Nothing is committed.

A file the project already has is never overwritten: a patch that does not fit (the project changed that part
of the file) is reported and skipped, and you merge it by hand. `.ai/plugins.yaml` is left alone if it exists.
Review the result like any change to `tools/` (code owners) before committing.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent
# Template commits of the 1.5.0 change: BASE is the template before plugins, HEAD the last commit of 1.5.0.
BASE, HEAD = "6ced4e7", "a84d9bb"
FILES = [".ai/plugins.yaml", ".ai/README.md", "tools/agents_sync.py", "AGENTS.md"]  # the template changelog stays in the template


def git(cwd: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=check)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("project", type=Path, help="root of the existing project (a git repository)")
    parser.add_argument("--dry-run", action="store_true", help="check the patches, change nothing")
    parser.add_argument("--no-sync", action="store_true", help="do not run agents_sync.py afterwards")
    args = parser.parse_args()
    project = args.project.resolve()

    if project == TEMPLATE:
        sys.exit("upgrade_plugins: give the project to upgrade, not the template itself")
    if git(project, "rev-parse", "--show-toplevel").returncode != 0 or not (project / ".ai").is_dir():
        sys.exit(f"upgrade_plugins: {project} is not a git repository using the template (.ai/ missing)")
    if git(TEMPLATE, "cat-file", "-e", f"{HEAD}^{{commit}}").returncode != 0:
        sys.exit(f"upgrade_plugins: commits {BASE}..{HEAD} not found: run it from a full clone of the template")

    applied, skipped = [], []
    for path in FILES:
        target = project / path
        if path == ".ai/plugins.yaml" and target.exists():
            skipped.append((path, "already exists, left unchanged"))
            continue
        patch = git(TEMPLATE, "diff", "--binary", BASE, HEAD, "--", path, check=True).stdout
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
            elif args.dry_run:
                applied.append(path)
            elif git(project, "apply", str(patch_file)).returncode == 0:
                applied.append(path)
            else:
                skipped.append((path, "git apply failed"))
        finally:
            patch_file.unlink(missing_ok=True)

    verb = "would apply" if args.dry_run else "applied"
    for path in applied:
        print(f"{verb}: {path}")
    for path, why in skipped:
        print(f"skipped: {path} ({why})")

    failed_core = any(p == "tools/agents_sync.py" and why != "already applied" for p, why in skipped)
    if args.dry_run or args.no_sync:
        return 1 if failed_core else 0
    if failed_core:
        print("agents_sync.py was not patched: not regenerating. Merge it by hand, then run "
              "`python3 tools/agents_sync.py` in the project.")
        return 1
    sync = subprocess.run([sys.executable, "tools/agents_sync.py"], cwd=project)
    print(git(project, "status", "--short").stdout, end="")
    print("Review the diff (tools/ needs your code owners), then commit.")
    return sync.returncode


if __name__ == "__main__":
    sys.exit(main())
