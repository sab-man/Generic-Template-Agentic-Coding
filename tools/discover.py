#!/usr/bin/env python3
"""Collect the facts a repository shows about itself — any technology — for `/flow-start`.

    python3 tools/discover.py [PATH] [--json]

Read-only. Reports, each fact with its source path: kind of repository (empty, docs only, code),
languages (by file count), manifests and their notable dependencies (frameworks, test tools, data
stores, messaging), infrastructure (containers, compose services, Kubernetes, Helm, Terraform, PaaS
files), CI systems, schema migrations, API specs, documentation and ADRs, existing agent instructions,
environment variable NAMES from example files (never values, never `.env`), and git facts (remotes
without credentials, commit count and dates, contributor count, issue keys such as `PROJ-123` found
in commit messages — a hint of the tracker in use).

Facts are not decisions: `flow-explorer` writes them to `docs/discovery/README.md`, marked
`detected`, and the developer confirms or corrects each one (skill `flow-discovery`).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "target", "dist", "build", "out", ".next",
        ".gradle", ".idea", ".vscode", "vendor", "coverage", "graphify-out", ".terraform", ".mypy_cache",
        ".pytest_cache", ".tox", "bin", "obj"}
TEMPLATE_DIRS = {".ai", ".claude", ".opencode", ".agents", ".codex/agents", "docs/plans", "docs/discovery"}
# Files the template itself ships: not facts about the project.
TEMPLATE_FILES = {"docs/HOW-IT-WORKS.md", "docs/METRICS.md", "docs/NEW-PROJECT.md", "docs/NEW-PROJECT.fr.md",
                  "docs/adr/README.md",
                  "docs/adr/0000-template.md", "docs/adr/0001-agentic-development.md", "docs/plans/README.md",
                  "docs/specs/README.md", "docs/rex/README.md", ".github/workflows/agents.yml", ".gitlab-ci.yml"}
MAX_FILES = 30000
LANGUAGES = {
    ".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".java": "Java", ".kt": "Kotlin", ".scala": "Scala", ".go": "Go", ".rs": "Rust",
    ".cs": "C#", ".fs": "F#", ".rb": "Ruby", ".php": "PHP", ".swift": "Swift", ".m": "Objective-C",
    ".dart": "Dart", ".c": "C", ".h": "C/C++", ".cpp": "C++", ".cc": "C++", ".ex": "Elixir", ".exs": "Elixir",
    ".erl": "Erlang", ".clj": "Clojure", ".hs": "Haskell", ".lua": "Lua", ".r": "R", ".R": "R", ".jl": "Julia",
    ".sql": "SQL", ".vue": "Vue", ".svelte": "Svelte", ".sh": "Shell", ".ps1": "PowerShell", ".tf": "Terraform",
    ".ipynb": "Jupyter", ".sol": "Solidity", ".zig": "Zig", ".nim": "Nim", ".abap": "ABAP", ".cob": "COBOL",
}
MANIFESTS = ("package.json", "pyproject.toml", "requirements.txt", "setup.py", "Pipfile", "pom.xml",
             "build.gradle", "build.gradle.kts", "go.mod", "Cargo.toml", "composer.json", "Gemfile",
             "mix.exs", "pubspec.yaml", "Package.swift", "deno.json", "CMakeLists.txt", "Makefile")
# dependency substring → (what it is, kind)
NOTABLE = {
    "react": ("React", "front-end"), "next": ("Next.js", "front-end"), "vue": ("Vue", "front-end"),
    "nuxt": ("Nuxt", "front-end"), "@angular/core": ("Angular", "front-end"), "svelte": ("Svelte", "front-end"),
    "react-native": ("React Native", "mobile"), "expo": ("Expo", "mobile"), "flutter": ("Flutter", "mobile"),
    "express": ("Express", "back-end"), "@nestjs/core": ("NestJS", "back-end"), "fastify": ("Fastify", "back-end"),
    "django": ("Django", "back-end"), "fastapi": ("FastAPI", "back-end"), "flask": ("Flask", "back-end"),
    "spring-boot": ("Spring Boot", "back-end"), "quarkus": ("Quarkus", "back-end"), "micronaut": ("Micronaut", "back-end"),
    "laravel/framework": ("Laravel", "back-end"), "symfony/": ("Symfony", "back-end"), "rails": ("Rails", "back-end"),
    "gin-gonic/gin": ("Gin", "back-end"), "labstack/echo": ("Echo", "back-end"), "gofiber": ("Fiber", "back-end"),
    "actix-web": ("Actix", "back-end"), "axum": ("Axum", "back-end"), "phoenix": ("Phoenix", "back-end"),
    "Microsoft.AspNetCore": ("ASP.NET Core", "back-end"),
    "jest": ("Jest", "tests"), "vitest": ("Vitest", "tests"), "pytest": ("pytest", "tests"), "junit": ("JUnit", "tests"),
    "playwright": ("Playwright", "tests"), "cypress": ("Cypress", "tests"), "mocha": ("Mocha", "tests"),
    "testcontainers": ("Testcontainers", "tests"), "rspec": ("RSpec", "tests"), "xunit": ("xUnit", "tests"),
    "prisma": ("Prisma", "data"), "typeorm": ("TypeORM", "data"), "sequelize": ("Sequelize", "data"),
    "sqlalchemy": ("SQLAlchemy", "data"), "alembic": ("Alembic", "data"), "hibernate": ("Hibernate", "data"),
    "liquibase": ("Liquibase", "data"), "flyway": ("Flyway", "data"), "psycopg": ("PostgreSQL driver", "data"),
    "postgresql": ("PostgreSQL driver", "data"), "\"pg\"": ("PostgreSQL driver", "data"), "mysql": ("MySQL driver", "data"),
    "mongodb": ("MongoDB", "data"), "mongoose": ("MongoDB", "data"), "redis": ("Redis", "data"), "ioredis": ("Redis", "data"),
    "psycopg2": ("PostgreSQL driver", "data"), "mysql2": ("MySQL driver", "data"), "kafkajs": ("Kafka", "messaging"),
    "amqplib": ("RabbitMQ / AMQP", "messaging"), "grpcio": ("gRPC", "api"), "elasticsearch": ("Elasticsearch", "data"),
    "kafka": ("Kafka", "messaging"), "amqp": ("RabbitMQ / AMQP", "messaging"), "pika": ("RabbitMQ", "messaging"),
    "nats": ("NATS", "messaging"), "celery": ("Celery", "messaging"), "bullmq": ("BullMQ", "messaging"),
    "graphql": ("GraphQL", "api"), "grpc": ("gRPC", "api"), "openapi": ("OpenAPI tooling", "api"),
    "tailwindcss": ("Tailwind", "front-end"), "i18next": ("i18next", "front-end"), "storybook": ("Storybook", "front-end"),
    "keycloak": ("Keycloak", "auth"), "next-auth": ("NextAuth", "auth"), "passport": ("Passport", "auth"),
    "openai": ("OpenAI SDK", "ai"), "anthropic": ("Anthropic SDK", "ai"), "langchain": ("LangChain", "ai"),
    "torch": ("PyTorch", "ai"), "tensorflow": ("TensorFlow", "ai"), "pandas": ("pandas", "data"),
}
INFRA = {"Dockerfile": "container image", "Containerfile": "container image", "Chart.yaml": "Helm chart",
         "serverless.yml": "Serverless Framework", "Procfile": "Procfile (PaaS)", "vercel.json": "Vercel",
         "netlify.toml": "Netlify", "fly.toml": "Fly.io", "app.yaml": "App Engine / app spec",
         "skaffold.yaml": "Skaffold", "Tiltfile": "Tilt", "ansible.cfg": "Ansible", "Vagrantfile": "Vagrant"}
CI = {".github/workflows": "GitHub Actions", ".gitlab-ci.yml": "GitLab CI", "Jenkinsfile": "Jenkins",
      "azure-pipelines.yml": "Azure Pipelines", ".circleci/config.yml": "CircleCI",
      "bitbucket-pipelines.yml": "Bitbucket Pipelines", ".drone.yml": "Drone", ".travis.yml": "Travis CI"}
MIGRATIONS = ("migrations", "alembic", "db/migrate", "db/migration", "db/changelog", "prisma/migrations", "flyway")
AGENT_FILES = ("AGENTS.md", "CLAUDE.md", ".cursorrules", ".cursor/rules", ".github/copilot-instructions.md",
               ".windsurfrules", "GEMINI.md", "docs/discovery/existing-AGENTS.md", "docs/discovery/existing-CLAUDE.md")
NOTABLE_RE = [(re.compile(rf"(?<![\w]){re.escape(k)}(?![\w])", re.I), v) for k, v in NOTABLE.items()]
ISSUE_KEY = re.compile(r"\b([A-Z][A-Z0-9]{1,9})-\d{1,6}\b")


def files_of(root: Path) -> list[Path]:
    out: list[Path] = []
    template = (root / "tools/agents_sync.py").is_file()  # the template's own tooling is not the project
    stack = [root]
    while stack and len(out) < MAX_FILES:
        folder = stack.pop()
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            continue
        for entry in entries:
            rel = entry.relative_to(root).as_posix()
            if entry.is_dir():
                if (entry.name in SKIP or rel in TEMPLATE_DIRS or (template and rel == "tools")
                        or (entry / "pyvenv.cfg").is_file()):        # a virtual environment, whatever its name
                    continue
                stack.append(entry)
            elif entry.is_file() and not (template and (rel in TEMPLATE_FILES or rel == "README.md")
                                          and _is_template_file(root, rel)):
                out.append(entry)
    return out


def read(path: Path, limit: int = 400_000) -> str:
    try:
        return path.read_text(errors="ignore")[:limit]
    except OSError:
        return ""


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def git_facts(root: Path) -> dict:
    if not (root / ".git").exists() or not git(root, "rev-parse", "--git-dir"):
        return {}
    remotes = sorted({re.sub(r"//[^@/]+@", "//", line.split()[1]) for line in git(root, "remote", "-v").splitlines()
                      if len(line.split()) > 1})
    subjects = git(root, "log", "--format=%s", "-n", "2000")
    keys = Counter(k for k in ISSUE_KEY.findall(subjects) if k not in {"HTTP", "UTF", "ISO", "SHA", "CVE", "RFC"})
    return {"branch": git(root, "branch", "--show-current"),
            "remotes": remotes,
            "commits": int(git(root, "rev-list", "--count", "HEAD") or 0),
            "first_commit": git(root, "log", "--reverse", "--format=%cs", "--max-parents=0")[:10],
            "last_commit": git(root, "log", "-1", "--format=%cs"),
            "contributors": len(set(git(root, "log", "--format=%ae").splitlines())),
            "issue_keys": dict(keys.most_common(5))}


def discover(root: Path) -> dict:
    root = root.resolve()
    files = files_of(root)
    rels = [f.relative_to(root).as_posix() for f in files]
    languages = Counter(LANGUAGES[f.suffix] for f in files if f.suffix in LANGUAGES)
    manifests, notable = [], {}
    for f, rel in zip(files, rels):
        if f.name in MANIFESTS or f.suffix in (".csproj", ".sln", ".fsproj"):
            manifests.append(rel)
            text = read(f)
            for pattern, (name, kind) in NOTABLE_RE:
                if (name, kind) not in notable and pattern.search(text):
                    notable[(name, kind)] = rel
    infra = [(INFRA[f.name], rel) for f, rel in zip(files, rels) if f.name in INFRA]
    infra += [("Terraform", rel) for rel in rels if rel.endswith(".tf")][:3]
    compose = [rel for rel in rels if re.search(r"(^|/)(docker-)?compose[\w.-]*\.ya?ml$", rel)]
    services = []
    for rel in compose:
        services += [(img.split(":")[0].split("/")[-1], rel) for img in re.findall(r"^\s*image:\s*['\"]?([\w./:-]+)", read(root / rel), re.M)]
    k8s = [rel for rel in rels if rel.endswith((".yaml", ".yml")) and re.search(r"^kind:\s*(Deployment|Service|Ingress|StatefulSet)\b", read(root / rel, 20000), re.M)]
    ci = [(name, path) for path, name in CI.items() if (root / path).exists()
          and not (path == ".github/workflows" and {p.name for p in (root / path).glob("*.y*ml")} <= {"agents.yml"})]
    migrations = sorted({rel.split("/" + m + "/")[0] + "/" + m if "/" + m + "/" in "/" + rel else m
                         for rel in rels for m in MIGRATIONS if f"/{m}/" in "/" + rel})[:5]
    api_specs = [rel for rel in rels if re.search(r"(openapi|swagger)[\w.-]*\.(ya?ml|json)$|\.proto$|\.graphql$|asyncapi", rel, re.I)][:10]
    docs = [rel for rel in rels if re.match(r"(README|CONTRIBUTING|ARCHITECTURE)[\w.-]*$", rel, re.I)
            or (rel.startswith(("docs/", "doc/")) and rel.endswith((".md", ".adoc", ".rst")))]
    adrs = [rel for rel in docs if re.search(r"(adr|decisions?)/", rel, re.I) and not rel.lower().endswith("readme.md")]
    agent_files = [p for p in AGENT_FILES if (root / p).exists() and not _is_template_file(root, p)]
    env_names = []
    for rel in rels:
        if re.search(r"(^|/)\.env\.(example|sample|template|dist)$|(^|/)env\.example$", rel):
            env_names += [(m, rel) for m in re.findall(r"^\s*([A-Z][A-Z0-9_]+)\s*=", read(root / rel), re.M)]
    code = sum(languages.values())
    kind = "empty" if not files else ("code" if code else "docs-only")
    return {"root": str(root), "kind": kind, "files": len(files), "truncated": len(files) >= MAX_FILES,
            "languages": dict(languages.most_common(8)), "manifests": manifests[:30],
            "notable": [{"name": n, "kind": k, "source": s} for (n, k), s in notable.items()],
            "infra": [{"name": n, "source": s} for n, s in infra[:15]],
            "compose_services": [{"image": i, "source": s} for i, s in services[:15]],
            "kubernetes": k8s[:5], "ci": [{"name": n, "source": s} for n, s in ci],
            "migrations": migrations, "api_specs": api_specs, "docs": docs[:20], "adrs": adrs[:20],
            "agent_instructions": agent_files,
            "env_names": [{"name": n, "source": s} for n, s in env_names[:40]],
            "git": git_facts(root)}


def _is_template_file(root: Path, rel: str) -> bool:
    """A file shipped by the template, unchanged in spirit: not a discovery (adopted projects keep theirs)."""
    if rel in TEMPLATE_FILES and rel != ".gitlab-ci.yml":
        return True
    text = read(root / rel, 3000)
    return ("agentic project" in text or "GENERATED by tools/agents_sync.py" in text
            or "Agentic checks for GitLab" in text or (rel == "CLAUDE.md" and "@AGENTS.md" in text)
            or (rel == "README.md" and "This project is developed agent-first" in text and len(text) < 600))


def markdown(facts: dict) -> str:
    out = [f"# Discovery — {facts['root']}", "", f"- **Kind:** {facts['kind']} ({facts['files']} files"
           + (", truncated" if facts["truncated"] else "") + ")"]
    if facts["languages"]:
        out.append("- **Languages (files):** " + ", ".join(f"{k} {v}" for k, v in facts["languages"].items()))
    sections = [
        ("Manifests", [f"`{m}`" for m in facts["manifests"]]),
        ("Frameworks and libraries", [f"{n['name']} ({n['kind']}) — `{n['source']}`" for n in facts["notable"]]),
        ("Infrastructure", [f"{i['name']} — `{i['source']}`" for i in facts["infra"]]
         + [f"compose service {s['image']} — `{s['source']}`" for s in facts["compose_services"]]
         + [f"Kubernetes manifest — `{k}`" for k in facts["kubernetes"]]),
        ("CI", [f"{c['name']} — `{c['source']}`" for c in facts["ci"]]),
        ("Schema migrations", [f"`{m}`" for m in facts["migrations"]]),
        ("API specs", [f"`{a}`" for a in facts["api_specs"]]),
        ("Documentation", [f"`{d}`" for d in facts["docs"]]),
        ("ADRs", [f"`{a}`" for a in facts["adrs"]]),
        ("Existing agent instructions (merge their rules)", [f"`{a}`" for a in facts["agent_instructions"]]),
        ("Environment variables (names only)", [f"{e['name']} — `{e['source']}`" for e in facts["env_names"]]),
    ]
    g = facts["git"]
    if g:
        sections.append(("Git", [f"branch `{g['branch']}`, {g['commits']} commits, {g['first_commit']} → {g['last_commit']}, "
                                 f"{g['contributors']} contributors"]
                         + [f"remote {r}" for r in g["remotes"]]
                         + ([f"issue keys in commits: {', '.join(f'{k} ({v})' for k, v in g['issue_keys'].items())} — "
                             "a tracker (Jira, YouTrack, Linear…) is likely" ] if g["issue_keys"] else [])))
    for title, items in sections:
        if items:
            out += ["", f"## {title}", ""] + [f"- {i}" for i in items]
    if facts["kind"] == "empty":
        out += ["", "Nothing to discover: greenfield — ask for the functional brief, then propose stack options."]
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    facts = discover(args.path)
    print(json.dumps(facts, indent=2) if args.json else markdown(facts), end="" if not args.json else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
