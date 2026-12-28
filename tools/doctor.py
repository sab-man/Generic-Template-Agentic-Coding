#!/usr/bin/env python3
"""Check that this machine and this repository are ready for agentic work.

    python3 tools/doctor.py            # all checks
    python3 tools/doctor.py --models   # list the models each token-based provider serves to you
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OK, WARN, FAIL = "ok  ", "warn", "FAIL"


def served_models(provider: dict) -> tuple[list[str] | None, str]:
    token = os.environ.get(provider["token_env"])
    if not token:
        return None, f"{provider['token_env']} is not set (ask your provider admin for a token)"
    request = urllib.request.Request(provider["base_url"].rstrip("/") + "/models",
                                     headers={"Authorization": f"Bearer {token}",
                                              # some gateways ban Python-urllib's default user agent
                                              "User-Agent": "flow-doctor/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        return None, f"answered HTTP {error.code}: {error.read()[:200].decode(errors='replace')}"
    except (urllib.error.URLError, TimeoutError) as error:
        return None, f"unreachable: {error}"
    return [m.get("id") for m in data.get("data", [])], "reachable"


def needed_models(llm: dict) -> dict[str, dict[str, set[str]]]:
    """provider -> tool -> models the generated agents will call (primary and fallbacks)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import agents_sync  # noqa: E402 — reuse the generator's resolution rules

    needed: dict[str, dict[str, set[str]]] = {}
    for tool in ("opencode", "claude", *(["codex"] if "codex" in llm["use"] else [])):
        refs = [v["ref"] for role in llm["roles"] for v in agents_sync.variants(llm, tool, role)]
        refs += [agents_sync.resolve_chain(llm, tool, None, llm["defaults"][k])[0] for k in ("model", "small_model")]
        for ref in refs:
            provider, model = ref.split("/", 1)
            needed.setdefault(provider, {}).setdefault(tool, set()).add(model)
    return needed


REQUIRED_CHECK = "flow-agents"  # job name in .github/workflows/agents.yml


def branch_protection() -> tuple[str, str]:
    """G7 holds only if the forge enforces it: required review, code-owner review, the `flow-agents` check."""
    if (ROOT / ".gitlab-ci.yml").is_file():
        return WARN, ("branch protection (GitLab): not checked from here — protect main, 'Pipelines must succeed', "
                      "approval rules and code-owner approval (gates.md, G7)")
    if not shutil.which("gh"):
        return WARN, "branch protection: not checked (gh not installed) — see .ai/workflow/gates.md, G7"
    result = subprocess.run(["gh", "api", "repos/{owner}/{repo}/branches/main/protection"],
                            cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        return WARN, "branch protection on main: not readable (no remote, no admin right, or none set) — see gates.md, G7"
    rules = json.loads(result.stdout)
    reviews = rules.get("required_pull_request_reviews") or {}
    status = rules.get("required_status_checks") or {}
    checks = set(status.get("contexts") or []) | {c.get("context") for c in status.get("checks") or []}
    missing = [name for name, ok in (("required review", bool(reviews)),
                                     ("code-owner review", reviews.get("require_code_owner_reviews")),
                                     (f"required status check '{REQUIRED_CHECK}'", REQUIRED_CHECK in checks))
               if not ok]
    return (WARN if missing else OK), "branch protection on main: " + ("missing " + ", ".join(missing) if missing else "ok")


WORKTREES_WARN_BYTES = 500 * 1024 * 1024
WORKTREES_WARN_COUNT = 5
DISK_WARN_BYTES = 15 * 1024 ** 3
DISK_FAIL_BYTES = 3 * 1024 ** 3
UNTAGGED_IMAGES_WARN = 10


def docker_context(root: Path) -> tuple[str, str] | None:
    """A Dockerfile without a `.dockerignore` that skips `.claude` and `.git` sends the agents' worktrees (each a full
    copy of the project, often 1 GB with its node_modules) to every `docker build`."""
    if not (list(root.glob("Dockerfile*")) or list(root.glob("*/Dockerfile*"))):
        return None
    ignore = root / ".dockerignore"
    lines = []
    if ignore.is_file():
        lines = [line.strip().lstrip("/").rstrip("/") for line in ignore.read_text().splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]

    def covered(entry: str) -> bool:
        return any(n == entry or n.endswith("/" + entry) or (entry == ".claude" and n.startswith(".claude/worktrees"))
                   for n in lines)

    missing = [entry for entry in (".claude", ".git") if not covered(entry)]
    if missing:
        return WARN, (f"docker build context: .dockerignore does not exclude {', '.join(missing)} — agent worktrees "
                      "(several GB) would be sent to every build; add them (and docs, tests, tools, .ai)")
    return OK, "docker build context: agent folders excluded"


def agent_worktrees(root: Path) -> tuple[str, str] | None:
    """Finished agent worktrees pile up (a full copy of the project each): the lead removes each one after integrating it."""
    folder = root / ".claude/worktrees"
    names = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    if not names:
        return None
    size = 0
    for current, _dirs, files in os.walk(folder):  # os.walk does not follow symlinks to directories
        for name in files:
            try:
                size += os.lstat(os.path.join(current, name)).st_size
            except OSError:
                pass
    megabytes = size // (1024 * 1024)
    if size > WORKTREES_WARN_BYTES or len(names) > WORKTREES_WARN_COUNT:
        return WARN, (f"agent worktrees: {len(names)} in .claude/worktrees, {megabytes} MB — remove the finished ones: "
                      "python3 tools/clean.py, then --apply")
    return OK, f"agent worktrees: {len(names)} in .claude/worktrees, {megabytes} MB"


def disk_space(root: Path) -> tuple[str, str]:
    """A full disk stops everything: the agents cannot even run a command to make room."""
    free = shutil.disk_usage(root).free
    level = FAIL if free < DISK_FAIL_BYTES else WARN if free < DISK_WARN_BYTES else OK
    return level, f"disk: {free / 1024 ** 3:.0f} GB free" + (
        "" if level == OK else " — python3 tools/clean.py --docker shows what can go")


def untagged_images() -> tuple[str, str] | None:
    """Every rebuild of a tag leaves the previous image behind, untagged and invisible."""
    try:
        listed = subprocess.run(["docker", "images", "--quiet", "--filter", "dangling=true"],
                                capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    count = len(set(listed.stdout.split()))
    if listed.returncode != 0 or not count:
        return None
    return (WARN if count > UNTAGGED_IMAGES_WARN else OK), (
        f"docker: {count} untagged image(s) on this machine" + (" — python3 tools/clean.py --docker" if count > UNTAGGED_IMAGES_WARN else ""))


def main() -> int:
    llm = yaml.safe_load((ROOT / ".ai/llm.yaml").read_text())

    if "--models" in sys.argv:
        for pid, provider in llm["providers"].items():
            if provider.get("token_env") and provider.get("base_url"):
                served, message = served_models(provider)
                print(f"# {pid}: {message}")
                print("\n".join(sorted(served or [])))
        return 0

    results: list[tuple[str, str]] = []
    for tool, key, env in (("OpenCode", "opencode", "AGENTIC_LLM_OPENCODE"), ("Claude Code", "claude_code", "AGENTIC_LLM_CLAUDE_CODE"),
                           ("Codex", "codex", "AGENTIC_LLM_CODEX")):
        if key not in llm["use"]:  # Codex is optional
            continue
        providers = os.environ.get(env) or ",".join(llm["use"][key])
        results.append((OK, f"{tool} providers: {providers}" + (" (local override)" if os.environ.get(env) else "")))
    for pid, by_tool in sorted(needed_models(llm).items()):
        provider = llm["providers"][pid]
        wanted = set().union(*by_tool.values())
        tools = " + ".join({"opencode": "OpenCode", "claude": "Claude Code", "codex": "Codex"}[t] for t in sorted(by_tool))
        if provider.get("token_env") and provider.get("base_url"):
            served, message = served_models(provider)
            if served is None:
                results.append((FAIL, f"provider {pid} ({tools}): {message}"))
            else:
                missing = sorted(wanted - set(served))
                results.append((FAIL if missing else OK, f"provider {pid} ({tools}): {len(served)} models served"
                                + (f"; not served: {', '.join(missing)} — run --models" if missing else "")))
        elif pid == "opencode-go":
            results.append((WARN, f"provider opencode-go ({tools}): connect it in OpenCode with /connect (not checkable from here)"))
        elif pid == "anthropic":
            if "claude" in by_tool:
                results.append((OK if shutil.which("claude") else FAIL, "provider anthropic (Claude Code): log in with a Claude account"))
            if "opencode" in by_tool:
                key = bool(os.environ.get("ANTHROPIC_API_KEY"))
                results.append((OK if key else FAIL, "provider anthropic (OpenCode): ANTHROPIC_API_KEY " + ("set" if key else "is not set")))
        elif pid == "openai" and "codex" in by_tool:
            results.append((OK if shutil.which("codex") else WARN, "provider openai (Codex): `codex login`, and trust the "
                            "project (Codex asks when it opens it) — otherwise it ignores .codex/agents"))

    for tool, why in (("opencode", "default agentic tool"), ("claude", "Claude Code, Opus/Fable tasks"),
                      ("codex", "optional"), ("git", "required")):
        results.append((OK if shutil.which(tool) else (FAIL if tool in ("opencode", "git") else WARN),
                        f"{tool}: {'found' if shutil.which(tool) else 'not found'} ({why})"))

    mcp = (yaml.safe_load((ROOT / ".ai/mcp.yaml").read_text()) or {}).get("servers", {})
    for name, srv in mcp.items():
        if not srv.get("enabled") or "command" not in srv:
            continue
        binary = srv["command"][0]
        graph = next((a for a in srv["command"][1:] if a.endswith("graph.json")), None)
        if not shutil.which(binary):
            results.append((WARN, f"mcp {name}: '{binary}' not on PATH — {srv.get('setup', '')}"))
        elif graph and not (ROOT / graph).is_file():
            results.append((WARN, f"mcp {name}: graph missing ({graph}) — {srv.get('setup', '')}"))
        else:
            results.append((OK, f"mcp {name}: ready"))

    gitmodules = ROOT / ".gitmodules"
    declared = re.findall(r"path = \.ai/contexts/(\S+)", gitmodules.read_text()) if gitmodules.is_file() else []
    for ctx in declared:  # shared contexts added with `init.py --context`
        present = any((ROOT / ".ai/contexts" / ctx).glob("*"))
        results.append((OK if present else WARN, f"context .ai/contexts/{ctx}: {'present' if present else 'missing — git submodule update --init'}"))

    sync = subprocess.run([sys.executable, str(ROOT / "tools/agents_sync.py"), "--check"], capture_output=True, text=True)
    results.append((OK if sync.returncode == 0 else FAIL, "generated agent files: " + sync.stdout.strip().splitlines()[-1]))

    project = (ROOT / ".ai/project.md").read_text()
    left = sorted(set(re.findall(r"\{\{(\w+)\}\}", project)))
    results.append((WARN if left else OK, "project charter: " + (
        f"to fill in .ai/project.md ({', '.join(left[:8])}{'…' if len(left) > 8 else ''}) — run /flow-start" if left else "filled")))
    if "{{STACKS}}" in project:
        results.append((WARN, "stack: not decided — /flow-start runs tools/stack.py detect and asks you"))
    refs = ROOT / ".ai/references/README.md"
    if "{{" not in project and refs.is_file() and "`<path>`" in refs.read_text():
        results.append((WARN, "references: .ai/references/README.md still empty — walking skeleton or /flow-start step 6"))

    owners = next((p for p in (ROOT / ".github/CODEOWNERS", ROOT / ".gitlab/CODEOWNERS") if p.is_file()),
                  ROOT / ".github/CODEOWNERS")
    owners_text = owners.read_text() if owners.is_file() else "{{"
    results.append((WARN if "{{" in owners_text else OK,
                    "code owners: " + ("set them in .github/CODEOWNERS (init --owners)" if "{{" in owners_text else "set")))
    results.append(branch_protection())
    for check in (docker_context(ROOT), agent_worktrees(ROOT), disk_space(ROOT), untagged_images()):
        if check:
            results.append(check)

    for level, text in results:
        print(f"[{level}] {text}")
    return 1 if any(level == FAIL for level, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
