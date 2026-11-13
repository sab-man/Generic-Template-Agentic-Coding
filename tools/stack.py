#!/usr/bin/env python3
"""Detect the stack of a repository, and apply a stack choice to the project files.

    python3 tools/stack.py detect [PATH]          # what the files say: stacks, folders, suggested commands
    python3 tools/stack.py apply --stack react-ts [--stack springboot] [--dir STACK=FOLDER] \
        [--cmd [STACK:]KEY=COMMAND ...] [--github-packages @scope] [--prune]

The stack is never imposed by the template: `/flow-start` runs `detect`, proposes the result to the
developer (or asks, on an empty repository), records the choice as an ADR, then runs `apply`.

Stacks with a pack (`.ai/stacks/<stack>.md`, baseline + gotchas + default commands): react-ts,
springboot, python. Any other stack is `generic`: its commands come from `detect` (go, rust, dotnet,
node…) or from `--cmd`, and `/flow-start` writes its pack from `.ai/stacks/generic.md`.

`apply` fills the Stack and Commands sections of .ai/project.md and uncomments the toolchain lines of
the chosen stacks in the CI file (.github/workflows/agents.yml or .gitlab-ci.yml). `--prune` deletes
the packs of the stacks not chosen. Running it again with another choice rewrites the commands.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = ("install", "run", "lint", "typecheck", "test", "build", "e2e")
ROWS = {"install": "install", "run": "run locally", "lint": "lint", "typecheck": "type-check / compile",
        "test": "unit tests", "build": "build", "e2e": "e2e (browser QA)"}
COMMANDS = {
    "react-ts": dict(install="npm ci", run="npm run dev", lint="npm run lint", typecheck="npx tsc --noEmit",
                     test="npx vitest run", build="npm run build", e2e="npx playwright test"),
    "springboot": dict(install="./mvnw -q -DskipTests install", run="./mvnw spring-boot:run",
                       lint="./mvnw -q spotless:check (if configured)", typecheck="./mvnw -q compile",
                       test="./mvnw -q test", build="./mvnw -q verify", e2e="—"),
    "python": dict(install="uv sync", run="uv run python -m app", lint="uv run ruff check .",
                   typecheck="uv run mypy .", test="uv run pytest -q", build="uv build", e2e="—"),
    "generic": {key: "{{CMD_" + key.upper() + "}}" for key in KEYS},
}
# Commands suggested by `detect` for stacks without a pack (they become `generic` + `--cmd`).
SUGGESTED = {
    "node": dict(install="npm ci", run="npm start", lint="npm run lint", typecheck="—", test="npm test",
                 build="npm run build", e2e="—"),
    "go": dict(install="go mod download", run="go run .", lint="go vet ./...", typecheck="go build ./...",
               test="go test ./...", build="go build ./...", e2e="—"),
    "rust": dict(install="cargo fetch", run="cargo run", lint="cargo clippy -- -D warnings", typecheck="cargo check",
                 test="cargo test", build="cargo build --release", e2e="—"),
    "dotnet": dict(install="dotnet restore", run="dotnet run", lint="dotnet format --verify-no-changes",
                   typecheck="dotnet build --no-restore", test="dotnet test", build="dotnet build -c Release", e2e="—"),
    "gradle": dict(install="./gradlew assemble -x test", run="./gradlew run", lint="—", typecheck="./gradlew compileJava",
                   test="./gradlew test", build="./gradlew build", e2e="—"),
}
DEFAULT_DIRS = {"react-ts": "frontend", "springboot": "backend"}
SKIP = {".git", "node_modules", ".venv", "venv", "target", "dist", "build", ".ai", "docs", "tools", ".github",
        ".gitlab", ".claude", ".opencode", ".agents", "graphify-out"}


# ---------------------------------------------------------------- detect

def read(path: Path) -> str:
    try:
        return path.read_text(errors="ignore")
    except OSError:
        return ""


def detect_folder(folder: Path) -> list[tuple[str, str]]:
    """(stack, evidence) found in one folder, most specific first."""
    found = []
    package = folder / "package.json"
    if package.is_file():
        text = read(package)
        typed = "typescript" in text or (folder / "tsconfig.json").is_file()
        if '"react"' in text and typed:
            found.append(("react-ts", "package.json with react + typescript"))
        else:
            found.append(("node", "package.json" + (" (typescript)" if typed else "")))
    for build in ("pom.xml", "build.gradle", "build.gradle.kts"):
        if (folder / build).is_file():
            spring = "spring-boot" in read(folder / build) or "org.springframework.boot" in read(folder / build)
            found.append(("springboot" if spring else ("gradle" if "gradle" in build else "generic"),
                          build + (" with Spring Boot" if spring else "")))
            break
    if any((folder / f).is_file() for f in ("pyproject.toml", "requirements.txt", "setup.py")):
        found.append(("python", next(f for f in ("pyproject.toml", "requirements.txt", "setup.py") if (folder / f).is_file())))
    if (folder / "go.mod").is_file():
        found.append(("go", "go.mod"))
    if (folder / "Cargo.toml").is_file():
        found.append(("rust", "Cargo.toml"))
    if list(folder.glob("*.csproj")) or list(folder.glob("*.sln")):
        found.append(("dotnet", "*.csproj / *.sln"))
    return found


def detect(root: Path) -> list[dict]:
    """Stacks of the repository root and of its first-level folders (monorepo)."""
    out = []
    folders = [root] + sorted(p for p in root.iterdir() if p.is_dir() and p.name not in SKIP and not p.name.startswith("."))
    for folder in folders:
        for stack, evidence in detect_folder(folder):
            pack = stack if stack in COMMANDS else "generic"
            out.append({"stack": pack, "detected": stack, "dir": "." if folder == root else folder.name,
                        "evidence": evidence, "commands": COMMANDS[stack] if stack in COMMANDS else SUGGESTED.get(stack, {})})
    return out


def suggestion(found: list[dict]) -> str:
    """The `apply` command line that matches what was detected."""
    if not found:
        return "nothing detected — empty repository: ask the developer, then `apply --stack <pack or generic> --cmd …`"
    args = []
    for item in found:
        args.append(f"--stack {item['stack']}")
        if item["dir"] != ".":
            args.append(f"--dir {item['stack']}={item['dir']}")
        if item["stack"] == "generic":
            prefix = f"{item['stack']}:" if len(found) > 1 else ""
            args += [f'--cmd {prefix}{k}="{v}"' for k, v in item["commands"].items() if v != "—"]
    return "python3 tools/stack.py apply " + " ".join(args)


# ---------------------------------------------------------------- apply

def stack_dirs(stacks: list[str], overrides: list[str]) -> dict[str, str]:
    """Folder of each stack: the root for a single stack, one folder per stack for a monorepo."""
    dirs = {stack: DEFAULT_DIRS.get(stack, stack) if len(stacks) > 1 else "." for stack in stacks}
    for item in overrides:
        stack, _, folder = item.partition("=")
        if stack not in dirs or not folder:
            sys.exit(f"--dir {item}: expected STACK=FOLDER with a STACK given by --stack")
        dirs[stack] = folder
    return dirs


def stack_commands(stacks: list[str], overrides: list[str]) -> dict[str, dict[str, str]]:
    """Commands per stack: the pack defaults, then `--cmd KEY=COMMAND` (or `--cmd STACK:KEY=COMMAND`)."""
    out = {stack: dict(COMMANDS[stack]) for stack in stacks}
    for item in overrides:
        key, _, command = item.partition("=")
        stack, _, key = key.rpartition(":")
        targets = [stack] if stack else stacks
        if key not in KEYS or not command or any(t not in out for t in targets):
            sys.exit(f"--cmd {item}: expected [STACK:]KEY=COMMAND with KEY in {', '.join(KEYS)} and STACK given by --stack")
        for target in targets:
            out[target][key] = command
    return out


def unset(command: str) -> bool:
    return "{{" in command or command == "—" or "(if configured)" in command


def commands(stacks: list[str], dirs: dict[str, str], per_stack: dict[str, dict[str, str]]) -> dict[str, str]:
    """Key -> command for .ai/project.md: a single stack as is, several stacks chained from their folder."""
    if len(stacks) == 1 and dirs[stacks[0]] == ".":
        return dict(per_stack[stacks[0]])
    out = {}
    for key in KEYS:
        parts = [f"(cd {dirs[s]} && {per_stack[s][key]})" for s in stacks if not unset(per_stack[s][key])]
        out[key] = (" & " if key == "run" else " && ").join(parts) or "—"
    return out


def ci_toolchain(text: str, stacks: list[str], dirs: dict[str, str], packages_scope: str | None) -> str:
    """Uncomment the setup lines of the chosen stacks (others stay commented); point caches at their folder."""
    mono = len(stacks) > 1
    registry = f", registry-url: https://npm.pkg.github.com, scope: '{packages_scope}'" if packages_scope else ""
    kept = []
    for line in text.splitlines(True):
        marker = re.match(r"(\s*)#([\w-]+) (.*)", line, re.S)
        if not marker or marker.group(2) not in stacks:
            kept.append(line)
            if packages_scope and "run: python3 tools/ci.py verify" in line and "NODE_AUTH_TOKEN" not in text:
                indent = re.match(r"\s*", line).group(0)
                kept.append(f"{indent}env:\n{indent}  NODE_AUTH_TOKEN: ${{{{ secrets.PACKAGES_TOKEN }}}}\n")
            continue
        stack, indent, body = marker.group(2), marker.group(1), marker.group(3)
        folder = dirs[stack]
        if "cache: npm" in body:
            path = f", cache-dependency-path: {folder}/package-lock.json" if mono else ""
            body = body.replace("cache: npm", f"cache: npm{path}{registry}")
        elif mono and "cache: maven" in body:
            body = body.replace("cache: maven", f"cache: maven, cache-dependency-path: {folder}/pom.xml")
        kept.append(indent + body)
    return "".join(kept)


def set_line(text: str, label: str, value: str) -> str:
    """Replace the value of `- **<label>:** …` in .ai/project.md, keeping a trailing comment."""
    return re.sub(rf"^(- \*\*{re.escape(label)}:\*\* ).*?(\s*<!--.*-->)?$",
                  lambda m: m.group(1) + value + (m.group(2) or ""), text, count=1, flags=re.M)


def fill_project(text: str, stacks: list[str], dirs: dict[str, str], cmds: dict[str, str]) -> str:
    text = set_line(text, "Stack pack(s)", ", ".join(stacks))
    text = set_line(text, "Layout", "monorepo — " + ", ".join(f"`{dirs[s]}/` ({s})" for s in stacks)
                    if len(stacks) > 1 else ("single project at the root" if dirs[stacks[0]] == "."
                                             else f"single project in `{dirs[stacks[0]]}/`"))
    for key, row in ROWS.items():
        command = cmds.get(key, "")
        if command and "{{" not in command:
            text = re.sub(rf"^\|\s*{re.escape(row)}\s*\|.*\|\s*$", f"| {row} | {command} |", text, count=1, flags=re.M)
    return text


def apply(root: Path, stacks: list[str], dir_overrides: list[str], cmd_overrides: list[str],
          packages_scope: str | None = None, prune: bool = False) -> None:
    dirs = stack_dirs(stacks, dir_overrides)
    cmds = commands(stacks, dirs, stack_commands(stacks, cmd_overrides))
    charter = root / ".ai/project.md"
    charter.write_text(fill_project(charter.read_text(), stacks, dirs, cmds))
    for ci in (root / ".github/workflows/agents.yml", root / ".gitlab-ci.yml"):
        if ci.is_file():
            ci.write_text(ci_toolchain(ci.read_text(), stacks, dirs, packages_scope if "github" in str(ci) else None))
    if prune:
        for pack in (root / ".ai/stacks").glob("*.md"):
            if pack.stem not in stacks and pack.stem != "generic":
                pack.unlink()
    left = [ROWS[k] for k in ("install", "lint", "typecheck", "test", "build") if unset(cmds.get(k, "{{"))]
    print(f"stack: {', '.join(stacks)} applied to .ai/project.md and the CI file"
          + (f"; commands still to fill: {', '.join(left)}" if left else ""))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    d = sub.add_parser("detect")
    d.add_argument("path", nargs="?", type=Path, default=ROOT)
    d.add_argument("--json", action="store_true")
    a = sub.add_parser("apply")
    a.add_argument("--stack", action="append", choices=sorted(COMMANDS), required=True)
    a.add_argument("--dir", action="append", default=[], metavar="STACK=FOLDER")
    a.add_argument("--cmd", action="append", default=[], metavar="[STACK:]KEY=COMMAND")
    a.add_argument("--github-packages", default=None, metavar="@SCOPE")
    a.add_argument("--prune", action="store_true", help="delete the packs of the stacks not chosen")
    args = parser.parse_args()

    if args.action == "detect":
        found = detect(args.path.resolve())
        if args.json:
            print(json.dumps({"found": found, "apply": suggestion(found)}, indent=2))
            return 0
        for item in found:
            print(f"- {item['dir']}: {item['detected']} ({item['evidence']}) → pack `{item['stack']}`")
        print(("Suggested: " if found else "") + suggestion(found))
        return 0
    apply(ROOT, args.stack, args.dir, args.cmd, args.github_packages, args.prune)
    return 0


if __name__ == "__main__":
    sys.exit(main())
