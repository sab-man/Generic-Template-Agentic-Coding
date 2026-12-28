#!/usr/bin/env python3
"""Give back the disk space of finished agent work. Shows what it would do; deletes only with --apply.

    python3 tools/clean.py                                  # finished agent worktrees: list them
    python3 tools/clean.py --apply                          # remove them
    python3 tools/clean.py --apply .claude/worktrees/x      # only this one, just integrated (no idle time needed)
    python3 tools/clean.py --docker [--images me/app] [--keep 3] [--apply]   # Docker leftovers as well

A worktree of `.claude/worktrees/` is removed only when nothing can be lost: no uncommitted change, every commit
already in the current or the default branch (cherry-picks are recognised), no ignored file that looks like data or a
secret and differs from the main checkout, not locked, no process inside, and no activity for --idle minutes
(another session may have just created it). Anything else is kept, with the reason. Its `worktree-*` branch goes
with it; the hash is printed, so `git branch <name> <hash>` brings it back.

--docker removes untagged images older than a day and build cache unused for a week, for the whole machine. With
--images, it also removes the old tags of that repository, except `latest` and the --keep newest images: name only
repositories you push to a registry. Containers and volumes are never touched.
"""
from __future__ import annotations

import argparse
import filecmp
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRECIOUS = (".env", ".env.*", "*.db", "*.sqlite", "*.sqlite3", "*.dump", "*.pem", "*.key")
DEPENDENCIES = {"node_modules", ".venv", "venv", "site-packages", "target", "vendor"}
DOCKER_PRUNE = (["docker", "image", "prune", "--force", "--filter", "until=24h"],
                ["docker", "builder", "prune", "--force", "--filter", "until=168h"])


def run(*command: str) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return run("git", "--no-optional-locks", "-C", str(cwd), *args)


def worktrees(root: Path) -> list[dict]:
    """The worktrees git knows, the main checkout first: path, HEAD, branch, locked."""
    found = []
    for block in git(root, "worktree", "list", "--porcelain").stdout.strip().split("\n\n"):
        entry = dict(line.partition(" ")[::2] for line in block.splitlines())
        if "worktree" in entry:
            found.append({"path": Path(entry["worktree"]).resolve(), "head": entry.get("HEAD", ""), "locked": entry.get("locked"),
                          "branch": entry.get("branch", "").removeprefix("refs/heads/")})
    return found


def bases(main: Path) -> list[str]:
    """Where integrated work can be: the branch checked out in the main checkout, and the default branch."""
    default = git(main, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").stdout.strip()
    refs = ["HEAD", default, "origin/main", "origin/master", "main", "master"]
    return [ref for ref in dict.fromkeys(refs) if ref and git(main, "rev-parse", "--verify", "--quiet", ref).returncode == 0]


def integrated(main: Path, head: str) -> bool:
    for base in bases(main):
        cherry = git(main, "cherry", base, head)
        merges = git(main, "rev-list", "--merges", f"{base}..{head}")  # `git cherry` says nothing about merges
        if cherry.returncode == merges.returncode == 0 and not merges.stdout.strip() \
                and not any(line.startswith("+") for line in cherry.stdout.splitlines()):
            return True
    return False


def uncommitted(path: Path) -> tuple[int, list[Path]]:
    """Number of real changes, and the untracked symlinks (a linked `node_modules`), which hold nothing."""
    status = git(path, "status", "--porcelain", "-z", "--untracked-files=all")
    if status.returncode != 0:
        return 1, []
    changes, links = 0, []
    for entry in filter(None, status.stdout.split("\0")):
        target = path / entry[3:]
        if entry.startswith("??") and target.is_symlink():
            links.append(target)
        else:
            changes += 1
    return changes, links


def precious(main: Path, path: Path) -> list[str]:
    listed = git(path, "ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--",
                 *(f":(glob)**/{pattern}" for pattern in PRECIOUS)).stdout
    return [name for name in filter(None, listed.split("\0"))
            if not DEPENDENCIES & set(Path(name).parts) and not (path / name).is_symlink()
            and not ((main / name).is_file() and filecmp.cmp(path / name, main / name, shallow=False))]


def in_use(path: Path) -> bool:
    """A process works inside (Linux only; elsewhere the idle time is the protection)."""
    for link in Path("/proc").glob("[0-9]*/cwd"):
        try:
            if Path(os.readlink(link)).is_relative_to(path):
                return True
        except OSError:
            continue
    return False


def idle_minutes(path: Path) -> float:
    admin = Path(git(path, "rev-parse", "--absolute-git-dir").stdout.strip() or path)
    times = [p.stat().st_mtime for p in (path, admin / "HEAD", admin / "index", admin / "logs/HEAD") if p.exists()]
    return (time.time() - max(times)) / 60


def why_kept(main: Path, tree: dict, idle: float) -> str | None:
    """The reason to keep a worktree, or None when nothing would be lost."""
    path = tree["path"]
    if tree["locked"] is not None:
        return f"locked {tree['locked']}".strip()
    if in_use(path):
        return "a process is working in it"
    changes, _links = uncommitted(path)
    if changes:
        return f"{changes} uncommitted change(s)"
    if not integrated(main, tree["head"]):
        return "commits not integrated"
    if files := precious(main, path):
        return "ignored files to check: " + ", ".join(files[:3]) + ("…" if len(files) > 3 else "")
    if (quiet := idle_minutes(path)) < idle:
        return f"active {quiet:.0f} min ago"
    return None


def remove(main: Path, tree: dict) -> str | None:
    """Remove a finished worktree and its agent branch; the error message if git refuses."""
    path = tree["path"]
    for link in uncommitted(path)[1]:
        link.unlink()
    result = git(main, "worktree", "remove", str(path))
    if result.returncode != 0 and "submodules" in result.stderr and uncommitted(path)[0] == 0:
        result = git(main, "worktree", "remove", "--force", str(path))  # git asks for it as soon as a submodule exists
    if result.returncode != 0:
        return result.stderr.strip()
    if tree["branch"].startswith("worktree-"):
        git(main, "branch", "-D", tree["branch"])
    return None


def clean_worktrees(root: Path, only: list[Path], idle: float, apply: bool) -> int:
    known = worktrees(root)
    if not known:
        print("worktrees: not a git repository")
        return 1
    main = known[0]["path"]
    trees = [t for t in known[1:] if t["path"].is_dir() and t["path"].is_relative_to(main / ".claude/worktrees")]
    wanted = {path.resolve() for path in only}
    if unknown := wanted - {t["path"] for t in trees}:
        print("not an agent worktree of this repository: " + ", ".join(map(str, sorted(unknown))))
        return 1
    failed = 0
    for tree in trees:
        if wanted and tree["path"] not in wanted:
            continue
        name, where = tree["path"].name, f"{tree['branch'] or 'detached'} {tree['head'][:9]}"
        if reason := why_kept(main, tree, 0 if wanted else idle):
            print(f"kept     {name} ({where}): {reason}")
        elif not apply:
            print(f"finished {name} ({where})")
        elif error := remove(main, tree):
            failed += 1
            print(f"FAILED   {name} ({where}): {error}")
        else:
            print(f"removed  {name} ({where})")
    if not trees:
        print("worktrees: none in .claude/worktrees")
    return 1 if failed else 0


def old_tags(images: list[dict], keep: int) -> list[str]:
    """Tags of every image but the `keep` newest; `latest` always stays. `images`: lines of `docker image ls`."""
    created = {image["ID"]: image["CreatedAt"] for image in images}
    newest = set(sorted(created, key=created.get, reverse=True)[:keep])
    return [f"{image['Repository']}:{image['Tag']}" for image in images
            if image["ID"] not in newest and image["Tag"] not in ("latest", "<none>")]


def clean_docker(repositories: list[str], keep: int, apply: bool) -> int:
    try:
        ready = run("docker", "version", "--format", "{{.Server.Version}}").returncode == 0
    except FileNotFoundError:
        ready = False
    if not ready:
        print("docker: not available, skipped")
        return 0
    commands = []
    for repository in repositories:
        listed = run("docker", "image", "ls", "--format", "{{json .}}", repository).stdout
        if tags := old_tags([json.loads(line) for line in listed.splitlines()], keep):
            commands.append(["docker", "image", "rm", *tags])
    failed = 0
    for command in [*commands, *DOCKER_PRUNE]:  # tags first: their layers may become untagged images
        print(("run      " if apply else "would run ") + " ".join(command))
        if apply:
            result = run(*command)
            print("         " + ((result.stdout if result.returncode == 0 else result.stderr).strip().splitlines() or ["done"])[-1])
            failed += result.returncode != 0
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("worktree", type=Path, nargs="*", help="only these worktrees (default: all the agents')")
    parser.add_argument("--apply", action="store_true", help="delete; without it, only show")
    parser.add_argument("--idle", type=float, default=120, metavar="MIN", help="minutes without activity (default 120)")
    parser.add_argument("--docker", action="store_true", help="also untagged images and old build cache")
    parser.add_argument("--images", action="append", default=[], metavar="REPOSITORY", help="with --docker: drop its old tags")
    parser.add_argument("--keep", type=int, default=3, metavar="N", help="images kept per repository (default 3)")
    args = parser.parse_args()
    if args.keep < 1 or args.images and not args.docker:
        parser.error("--keep needs at least 1, and --images needs --docker")
    status = clean_worktrees(ROOT, args.worktree, args.idle, args.apply)
    if args.docker:
        status |= clean_docker(args.images, args.keep, args.apply)
    if not args.apply:
        print("Nothing deleted: add --apply.")
    return status


if __name__ == "__main__":
    sys.exit(main())
