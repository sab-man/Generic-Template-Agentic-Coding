#!/usr/bin/env python3
"""Create a new project from this template.

    python3 tools/init.py ../my-app --name "My App" --purpose "Self-service portal for customers" \
        --owner "Jane Doe" --owners @my-org/tech-leads \
        [--stack react-ts [--stack springboot] [--dir STACK=FOLDER] [--cmd [STACK:]KEY=COMMAND ...]] \
        [--isolation none|per-user|per-tenant] [--forge github|gitlab] [--reference my-reference-repo] \
        [--context NAME=GIT_URL ...] [--design design-NAME ...] [--graphify]

Existing repository: `python3 tools/init.py <repo> --adopt [--name …]` installs the template INTO it
without overwriting its files: missing files are added; `.gitignore` and `CODEOWNERS` are completed;
an existing `AGENTS.md`, `CLAUDE.md`, Copilot instructions or MCP / tool settings are moved to
`docs/discovery/existing-*` (their rules are merged by `/flow-start`); any other file that already
exists is kept and listed. No commit: review `git status` (ideally on a branch `chore/agentic-template`).

The stack is optional. Without `--stack`, it stays to be decided: the first session (`/flow-start`)
explores the repository (`tools/stack.py detect`), proposes or asks, records the choice as an ADR and
applies it (`tools/stack.py apply`). With `--stack`, init applies it directly — same tool, same result.
Stacks: packs react-ts, springboot, python, or `generic` with its commands given by `--cmd`.

`--forge gitlab` installs .gitlab-ci.yml and .gitlab/CODEOWNERS instead of .github/.
`--github-packages @scope` adds the GitHub Packages registry (private npm packages) to the CI.
No `--reference` (greenfield): the reference graph is disabled and the first work item is the
walking skeleton, which creates the references to imitate (docs/NEW-PROJECT.md).

Copies the template (without its git history and without template-only files), fills
.ai/project.md, adds the optional context submodules, generates the agent files and makes the first commit.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stack as stacks  # noqa: E402
import design  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent.parent
ISOLATION = {
    "none": "none — single owner of all data",
    "per-user": "per user — a user never reads or changes another user's data",
    "per-tenant": "per tenant (client, organisation) — a tenant never reads or changes another tenant's data",
}
TEMPLATE_ONLY = {".git", "README.md", "TEMPLATE-CHANGELOG.md", "__pycache__", "graphify-out"}
# On --adopt: the project's version is moved aside (and read by /flow-start), the template's installed.
REPLACE_ASIDE = {"AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md", ".mcp.json", ".vscode/mcp.json",
                 "opencode.json", ".claude/settings.json"}
APPEND = {".gitignore", ".github/CODEOWNERS"}


def template_files() -> list[Path]:
    """Files of the template to install, relative to it."""
    out = []
    for path in sorted(TEMPLATE.rglob("*")):
        rel = path.relative_to(TEMPLATE)
        if path.is_file() and not (rel.parts[0] in TEMPLATE_ONLY or "__pycache__" in rel.parts
                                   or rel.parts[0] == "graphify-out"):
            out.append(rel)
    return out


def adopt_copy(dest: Path) -> dict[str, list[str]]:
    """Install the template into an existing repository without losing any of its files."""
    report: dict[str, list[str]] = {"added": [], "completed": [], "moved aside": [], "kept (template version not installed)": []}
    for rel in template_files():
        source, target, key = TEMPLATE / rel, dest / rel, rel.as_posix()
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            report["added"].append(key)
        elif key in APPEND:
            mine = target.read_text(errors="ignore")
            extra = [line for line in source.read_text().splitlines() if line.strip() and line not in mine.splitlines()]
            if extra:
                target.write_text(mine.rstrip("\n") + "\n\n# added by the agentic template\n" + "\n".join(extra) + "\n")
                report["completed"].append(key)
        elif key in REPLACE_ASIDE:
            aside = dest / "docs/discovery" / ("existing-" + key.replace("/", "_").lstrip("."))
            aside.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), aside)
            shutil.copy2(source, target)
            report["moved aside"].append(f"{key} → {aside.relative_to(dest).as_posix()}")
        elif target.read_bytes() != source.read_bytes():
            report["kept (template version not installed)"].append(key)
    return report


def disable_server(text: str, name: str) -> str:
    """Set `enabled: false` on one server of .ai/mcp.yaml, keeping the comments."""
    block = re.search(rf"^  {re.escape(name)}:\n(?:    .*\n|[ \t]*\n)*", text, re.M)
    if not block:
        return text
    body = re.sub(r"^(    enabled:\s*)true\b", r"\1false", block.group(0), count=1, flags=re.M)
    return text[:block.start()] + body + text[block.end():]


def run(cmd: list[str], cwd: Path) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def build_graphs(project: Path, reference: Path | None) -> None:
    """Code-only graphs (`graphify update`, no LLM). graphify-out/ stays out of both repositories."""
    if not shutil.which("graphify"):
        print('graphify not found — install with: uv tool install "graphifyy[mcp]"; skipping graphs')
        return
    run(["graphify", "update", "."], project)
    run(["graphify", "hook", "install"], project)
    if reference is None:
        return
    if (reference / ".git").is_dir():
        exclude = reference / ".git/info/exclude"
        if "graphify-out/" not in (exclude.read_text() if exclude.is_file() else ""):
            with exclude.open("a") as handle:
                handle.write("\ngraphify-out/\n")
        run(["graphify", "update", "."], reference)
    else:
        print(f"reference repository {reference} not found — clone it next to the project for graphify-reference")


def parse() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dest", type=Path)
    p.add_argument("--adopt", action="store_true", help="install into an existing repository, keeping its files")
    p.add_argument("--name", default=None, help="project name (default with --adopt: the folder name)")
    p.add_argument("--stack", action="append", default=[], choices=sorted(stacks.COMMANDS),
                   help="optional: without it, /flow-start detects or asks")
    p.add_argument("--dir", action="append", default=[], metavar="STACK=FOLDER",
                   help="folder of a stack in a monorepo (default: frontend / backend / <stack>)")
    p.add_argument("--cmd", action="append", default=[], metavar="[STACK:]KEY=COMMAND",
                   help=f"project command ({', '.join(stacks.KEYS)}); for a generic stack, or to override a pack")
    p.add_argument("--forge", choices=["github", "gitlab"], default="github", help="where CI and code owners live")
    p.add_argument("--github-packages", default=None, metavar="@SCOPE",
                   help="private npm packages on GitHub Packages (e.g. @my-org): registry and token in the CI")
    p.add_argument("--purpose", default="{{PURPOSE}}")
    p.add_argument("--owner", default="{{OWNER}}")
    p.add_argument("--users", default="{{USERS}}")
    p.add_argument("--layers", default="{{LAYERS}}", help="layers or modules of the system this project covers")
    p.add_argument("--isolation", choices=sorted(ISOLATION), default=None,
                   help="data isolation the product guarantees — drives the negative tests of the sensitive track")
    p.add_argument("--reference", default=None, help="reference repository to imitate (cloned next to the project)")
    p.add_argument("--owners", default="{{CODEOWNERS}}",
                   help="team or users who review changes to the agent rules (CODEOWNERS), e.g. @org/tech-leads")
    p.add_argument("--context", action="append", default=[], metavar="NAME=GIT_URL",
                   help="shared context repository added as a submodule at .ai/contexts/NAME (repeatable)")
    p.add_argument("--design", action="append", default=[], metavar="design-NAME",
                   help="design-system skill of .ai/design/ to use (repeatable; tools/design.py list)")
    p.add_argument("--graphify", action="store_true",
                   help="build the code graphs (this project + the reference repo next to it) and install the git hook")
    args = p.parse_args()
    if (args.dir or args.cmd) and not args.stack:
        p.error("--dir and --cmd need --stack (or run tools/stack.py apply later)")
    if not args.name and not args.adopt:
        p.error("--name is required (except with --adopt)")
    args.name = args.name or args.dest.resolve().name
    return args


def fill_charter(dest: Path, args: argparse.Namespace) -> None:
    values = {"PROJECT_NAME": args.name, "PURPOSE": args.purpose, "OWNER": args.owner, "USERS": args.users,
              "LAYERS": args.layers, "FORGE": args.forge,
              "REFERENCE_REPO": args.reference or "none yet — greenfield: the walking skeleton creates the references"}
    if args.isolation:
        values["ISOLATION"] = ISOLATION[args.isolation]
    if args.design:
        values["DESIGN_SYSTEM"] = "agent skill " + ", ".join(f"`{d}`" for d in args.design) + " (`.ai/design.yaml`)"
    charter = dest / ".ai/project.md"
    text = charter.read_text()
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    charter.write_text(text)


def setup_forge(dest: Path, args: argparse.Namespace) -> None:
    owners = dest / ".github/CODEOWNERS"
    owners.write_text(owners.read_text().replace("{{CODEOWNERS}}", args.owners))
    if args.forge == "gitlab" and (dest / ".gitlab-ci.yml").exists():
        print("existing .gitlab-ci.yml kept — add the job of tools/templates/gitlab-ci.yml to it")
        (dest / ".gitlab").mkdir(exist_ok=True)
        if not (dest / ".gitlab/CODEOWNERS").exists():
            shutil.move(str(owners), dest / ".gitlab/CODEOWNERS")
        if (dest / ".github/workflows/agents.yml").read_bytes() == (TEMPLATE / ".github/workflows/agents.yml").read_bytes():
            (dest / ".github/workflows/agents.yml").unlink()
    elif args.forge == "gitlab":
        (dest / ".gitlab").mkdir(exist_ok=True)
        shutil.move(str(owners), dest / ".gitlab/CODEOWNERS")
        shutil.copy(dest / "tools/templates/gitlab-ci.yml", dest / ".gitlab-ci.yml")
        shutil.rmtree(dest / ".github/workflows")


def main() -> int:
    args = parse()
    if args.stack:  # validate before copying anything
        stacks.stack_dirs(args.stack, args.dir)
        stacks.stack_commands(args.stack, args.cmd)
    dest = args.dest.resolve()
    if args.adopt:
        if not dest.is_dir():
            sys.exit(f"{dest}: --adopt needs an existing repository")
        if dest == TEMPLATE:
            sys.exit("--adopt: run it from the template on another repository")
        report = adopt_copy(dest)
    else:
        if dest.exists() and any(dest.iterdir()):
            sys.exit(f"{dest} exists and is not empty (existing repository: add --adopt)")
        shutil.copytree(TEMPLATE, dest, dirs_exist_ok=True,
                        ignore=lambda d, names: [n for n in names if n in TEMPLATE_ONLY and Path(d) == TEMPLATE or n == "__pycache__"])
        report = {}
    if not (dest / "README.md").exists():
        (dest / "README.md").write_text(
            f"# {args.name}\n\n{args.purpose}\n\nThis project is developed agent-first — start with `AGENTS.md`.\n"
            "Setup: `python3 tools/doctor.py`. First steps: `docs/NEW-PROJECT.md`. Method: `.ai/workflow/lifecycle.md`.\n"
        )
    fill_charter(dest, args)
    setup_forge(dest, args)
    if args.stack:
        stacks.apply(dest, args.stack, args.dir, args.cmd, args.github_packages, prune=True)

    mcp = dest / ".ai/mcp.yaml"
    text = mcp.read_text()
    text = (text.replace("../reference-repo/", f"../{args.reference}/") if args.reference
            else disable_server(text, "graphify-reference"))
    mcp.write_text(text)

    if not (dest / ".git").exists():
        run(["git", "init", "-q", "-b", "main"], dest)
    for item in args.context:
        name, _, url = item.partition("=")
        if not name or not url:
            sys.exit(f"--context {item}: expected NAME=GIT_URL")
        run(["git", "submodule", "add", url, f".ai/contexts/{name}"], dest)
    if args.design:
        design.set_use(dest, args.design)
    run([sys.executable, "tools/agents_sync.py"], dest)
    if args.graphify:
        build_graphs(dest, dest.parent / args.reference if args.reference else None)
    if args.adopt:
        for title, items in report.items():
            if items:
                print(f"\n{title} ({len(items)}):\n  " + "\n  ".join(items[:40]) + ("\n  …" if len(items) > 40 else ""))
        print(f"\nAdopted in {dest} — nothing committed. Review `git status`, then /flow-start: it discovers the "
              "stack and the context, and asks you to validate them.")
        return 0
    run(["git", "add", "-A"], dest)
    run(["git", "commit", "-q", "-m", f"chore: bootstrap {args.name} from the agentic template"], dest)

    print(f"\nCreated {dest}\nNext: cd {dest.name} && python3 tools/doctor.py, then /flow-start "
          f"({'stack: ' + ', '.join(args.stack) if args.stack else 'it will detect or ask the stack'}) — see docs/NEW-PROJECT.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
