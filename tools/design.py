#!/usr/bin/env python3
"""Choose and add the design-system skills of the project (catalogue `.ai/design/`).

    python3 tools/design.py list                      # catalogue, skills in use marked with *
    python3 tools/design.py use design-acme [...]     # select (replaces the list), regenerate agents
    python3 tools/design.py use                       # no design skill
    python3 tools/design.py new design-acme [--from design-example]   # copy a model to fill

The selection lives in `.ai/design.yaml` (`use`, `roles`); `tools/agents_sync.py` installs only the
selected skills and adds them to the skills of those roles.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^design-[a-z0-9][a-z0-9-]*$")


def catalogue(root: Path) -> dict[str, str]:
    """name -> one-line description, for every folder of .ai/design/ holding a SKILL.md."""
    out = {}
    for skill in sorted((root / ".ai/design").glob("*/SKILL.md")):
        desc = re.search(r"^description:\s*(.+)$", skill.read_text(), re.M)
        out[skill.parent.name] = desc.group(1).strip() if desc else ""
    return out


def selected(root: Path) -> list[str]:
    path = root / ".ai/design.yaml"
    return list((yaml.safe_load(path.read_text()) or {}).get("use") or []) if path.is_file() else []


def set_use(root: Path, names: list[str]) -> None:
    known = catalogue(root)
    if missing := [n for n in names if n not in known]:
        sys.exit(f"not in .ai/design/: {', '.join(missing)} — see: python3 tools/design.py list")
    path = root / ".ai/design.yaml"
    line = "use: [" + ", ".join(names) + "]"
    text = path.read_text() if path.is_file() else "roles: [flow-planner, flow-ui, flow-reviewer]\n"
    text = re.sub(r"^use:.*$", line, text, count=1, flags=re.M) if re.search(r"^use:", text, re.M) \
        else line + "\n" + text
    path.write_text(text)


def new(root: Path, name: str, model: str) -> Path:
    if not NAME.match(name):
        sys.exit(f"{name}: a design skill is named design-<name> (lower case, digits, dashes)")
    source, target = root / ".ai/design" / model, root / ".ai/design" / name
    if not (source / "SKILL.md").is_file():
        sys.exit(f"--from {model}: not in .ai/design/")
    if target.exists():
        sys.exit(f"{target.relative_to(root)} already exists")
    shutil.copytree(source, target)
    skill = target / "SKILL.md"
    skill.write_text(re.sub(r"^name:.*$", f"name: {name}", skill.read_text(), count=1, flags=re.M))
    return target


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    use = sub.add_parser("use")
    use.add_argument("names", nargs="*")
    use.add_argument("--no-sync", action="store_true", help="do not regenerate the agent files")
    make = sub.add_parser("new")
    make.add_argument("name")
    make.add_argument("--from", dest="model", default="design-example")
    args = p.parse_args(argv)

    if args.cmd == "list":
        inuse = set(selected(ROOT))
        for name, desc in catalogue(ROOT).items():
            print(f"{'*' if name in inuse else ' '} {name} — {desc[:110]}")
        return 0
    if args.cmd == "new":
        target = new(ROOT, args.name, args.model)
        print(f"created {target.relative_to(ROOT)} — replace its placeholders, then: python3 tools/design.py use {args.name}")
        return 0
    set_use(ROOT, args.names)
    print("design skills in use: " + (", ".join(args.names) or "none"))
    if not args.no_sync:
        return subprocess.run([sys.executable, str(ROOT / "tools/agents_sync.py")]).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
