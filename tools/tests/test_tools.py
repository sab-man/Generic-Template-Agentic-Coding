"""Regression tests of the template tools: python3 -m unittest discover -s tools/tests"""
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
TEMPLATE = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import yaml  # noqa: E402
import agents_sync  # noqa: E402
import ci  # noqa: E402
import codex_files  # noqa: E402
import effort  # noqa: E402
import gate  # noqa: E402
import init  # noqa: E402
import discover  # noqa: E402
import doctor  # noqa: E402
import metrics  # noqa: E402
import stack  # noqa: E402

PLAN = """---
status: approved
track: normal
---
# Plan

## Acceptance criteria
- AC1 works

## ADR impact
none

## Must NOT (guardrails)
- touch the billing module

## Durable rules
none

## Tasks
### Wave 1
- [ ] **T1 — one** · agent: `flow-implementer` · category: standard
  - Files: `src/a.py`,
    `src/b.py`
  - Shared: `schema`
- [ ] **T2 — two** · agent: `flow-ui` · category: standard
  - Files: `src/c.py`
"""


def write(folder: Path, text: str) -> Path:
    path = folder / "plan.md"
    path.write_text(text)
    return path


def approved(folder: Path, text: str) -> Path:
    """A plan whose approval hash matches its content."""
    path = write(folder, text)
    write(folder, text.replace("status: approved", f"status: approved\napproved_hash: {gate.material_hash(path)}"))
    return path


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class Gate(Tmp):
    def test_suffixed_heading_is_material(self):
        path = write(self.dir, PLAN)
        before = gate.material_hash(path)
        write(self.dir, PLAN.replace("touch the billing module", "touch anything"))
        self.assertNotEqual(before, gate.material_hash(path))

    def test_ticks_and_done_lines_keep_the_approval(self):
        path = approved(self.dir, PLAN)
        text = path.read_text().replace("- [ ] **T1", "- [x] **T1").replace(
            "  - Shared: `schema`", "  - Shared: `schema`\n  - Done: abc1234 · evidence/T1-one.md")
        path.write_text(text)
        self.assertTrue(gate.approval(path)[0])

    def test_material_change_invalidates_the_approval(self):
        path = approved(self.dir, PLAN)
        path.write_text(path.read_text().replace("- AC1 works", "- AC1 changed"))
        self.assertFalse(gate.approval(path)[0])

    def test_continuation_line_of_files(self):
        write(self.dir, PLAN)
        task = gate.Plan(self.dir).tasks[0]
        self.assertEqual(task.files, ["src/a.py", "src/b.py"])
        self.assertEqual(task.shared, ["schema"])

    def test_critic_verdict_bound_to_plan_version(self):
        path = write(self.dir, PLAN)
        (self.dir / "reviews").mkdir()
        review = self.dir / "reviews/plan-critic.md"
        review.write_text("VERDICT: OKAY\n")
        self.assertTrue(gate.Plan(self.dir).g2()[0])          # unbound review: accepted, flagged
        review.write_text(f"VERDICT: OKAY\nPLAN-HASH: {gate.material_hash(path)}\n")
        self.assertTrue(gate.Plan(self.dir).g2()[0])
        write(self.dir, PLAN.replace("AC1 works", "AC1 changed"))
        self.assertFalse(gate.Plan(self.dir).g2()[0])

    def test_template_placeholders_fail_g1_and_g3(self):
        template = (TEMPLATE / ".ai/workflow/templates/plan.md").read_text()
        write(self.dir, template)
        ok, message = gate.Plan(self.dir).g1()
        self.assertFalse(ok)
        self.assertIn("<state>", message)
        approved(self.dir, PLAN.replace("- AC1 works", "- AC1 works\n\n## Tasks2\n").replace(
            "`src/c.py`", "`<path>`"))
        ok, message = gate.Plan(self.dir).g3()
        self.assertFalse(ok)
        self.assertIn("<path>", message)

    def test_placeholder_regex_ignores_code(self):
        found = [m.group(0) for t in ("`List<String>`", "a < b and c > d", "x <= y", "line<br>")
                 for m in gate.PLACEHOLDER.finditer(t)]
        self.assertEqual(found, [])

    def test_approve_refuses_placeholders(self):
        write(self.dir, (TEMPLATE / ".ai/workflow/templates/plan.md").read_text())
        with redirect_stdout(io.StringIO()):
            self.assertEqual(gate.approve(self.dir, "plan"), 1)
        self.assertIn("status: draft", (self.dir / "plan.md").read_text())

    def test_g3_refuses_a_wave_sharing_a_file(self):
        approved(self.dir, PLAN.replace("`src/c.py`", "`src/a.py`"))
        ok, message = gate.Plan(self.dir).g3()
        self.assertFalse(ok)
        self.assertIn("T1 and T2", message)

    def test_g3_passes_an_independent_wave(self):
        approved(self.dir, PLAN)
        self.assertTrue(gate.Plan(self.dir).g3()[0])

    def test_g5_needs_task_and_wave_evidence(self):
        write(self.dir, PLAN)
        (self.dir / "evidence").mkdir()
        (self.dir / "evidence/T1-one.md").write_text("x")
        (self.dir / "evidence/T2-two.md").write_text("x")
        ok, message = gate.Plan(self.dir).g5()
        self.assertFalse(ok)
        self.assertIn("W1-integration", message)

    def test_g6_sensitive_needs_four_passes(self):
        write(self.dir, PLAN.replace("track: normal", "track: sensitive"))
        (self.dir / "reviews").mkdir()
        (self.dir / "reviews/final.md").write_text("VERDICT: APPROVE\n")
        self.assertFalse(gate.Plan(self.dir).g6()[0])
        for axis in ("F1", "F2", "F3", "F4"):
            (self.dir / f"reviews/{axis}.md").write_text("VERDICT: APPROVE\n")
        self.assertTrue(gate.Plan(self.dir).g6()[0])

    def test_g8_needs_an_outcome(self):
        write(self.dir, PLAN.replace("status: approved", "status: done"))
        self.assertFalse(gate.Plan(self.dir).g8()[0])
        (self.dir / "metrics.yaml").write_text("outcome: null\n")
        self.assertFalse(gate.Plan(self.dir).g8()[0])
        (self.dir / "metrics.yaml").write_text("outcome: accepted\n")
        self.assertTrue(gate.Plan(self.dir).g8()[0])

    def test_mockup_files_are_part_of_the_approval(self):
        path = approved(self.dir, PLAN)
        self.assertTrue(gate.Plan(self.dir).g1()[0])
        mock = self.dir / "mockups"
        mock.mkdir()
        (mock / "s1-list.html").write_bytes(b"<h1>List</h1>\n")
        before = gate.material_hash(path)
        (mock / "s2.html").write_text("<h1>y</h1>")
        self.assertNotEqual(gate.material_hash(path), before)
        (mock / "s2.html").unlink()
        approved(self.dir, PLAN)
        self.assertTrue(gate.approval(self.dir / "plan.md")[0])
        (mock / "s1-list.html").write_text("<h1>List changed</h1>")           # modified after approval
        ok, message = gate.approval(self.dir / "plan.md")
        self.assertFalse(ok)
        self.assertIn("mockups", message)
        (mock / "s1-list.html").write_bytes(b"<h1>List</h1>\r\n")              # same content, Windows line ending
        self.assertTrue(gate.approval(self.dir / "plan.md")[0])

    def test_mockups_yes_needs_files_a_screen_id_and_no_open_conflict(self):
        plan = PLAN.replace("## ADR impact", "## Mockups\n- Mockups: yes\n- S1 list — `mockups/s1.html`\n\n## ADR impact")
        write(self.dir, plan)
        self.assertIn("holds no file", gate.mockup_problem(self.dir / "plan.md"))
        (self.dir / "mockups").mkdir()
        (self.dir / "mockups/s1.html").write_text("<h1>x</h1>")
        self.assertIsNone(gate.mockup_problem(self.dir / "plan.md"))
        write(self.dir, plan.replace("- S1 list", "- list"))
        self.assertIn("no screen id", gate.mockup_problem(self.dir / "plan.md"))
        write(self.dir, plan + "\n")
        write(self.dir, plan.replace("- Mockups: yes", "- Mockups: yes\n- [CONFLICT: S1 shows a delete button, AC3 forbids it]"))
        self.assertIn("[CONFLICT", gate.mockup_problem(self.dir / "plan.md"))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(gate.approve(self.dir, "plan"), 1)
        self.assertFalse(gate.Plan(self.dir).g1()[0])

    def test_mockup_symlinks_are_refused(self):
        write(self.dir, PLAN)
        outside = self.dir / "outside"
        outside.mkdir()
        (outside / "s1.html").write_text("<h1>x</h1>")
        (self.dir / "mockups").mkdir()
        (self.dir / "mockups/linked").symlink_to(outside, target_is_directory=True)
        self.assertIn("symlink", gate.mockup_problem(self.dir / "plan.md"))
        self.assertFalse(gate.Plan(self.dir).g1()[0])
        (self.dir / "mockups/linked").unlink()
        (self.dir / "mockups/s1.html").symlink_to(outside / "s1.html")
        self.assertIn("symlink", gate.mockup_problem(self.dir / "plan.md"))
        (self.dir / "mockups/s1.html").unlink()
        self.assertIsNone(gate.mockup_problem(self.dir / "plan.md"))

    def test_mockups_no_changes_nothing(self):
        write(self.dir, PLAN.replace("## ADR impact", "## Mockups\n- Mockups: no\n\n## ADR impact"))
        self.assertIsNone(gate.mockup_problem(self.dir / "plan.md"))

    def test_skeleton_template_is_a_valid_plan(self):
        write(self.dir, (TEMPLATE / ".ai/workflow/templates/plan-skeleton.md").read_text())
        self.assertEqual(gate.placeholders(self.dir / "plan.md"), [])
        self.assertTrue(gate.Plan(self.dir).g1()[0])
        self.assertEqual(gate.Plan(self.dir).wave_clashes(), [])


class Rules(unittest.TestCase):
    def test_planned_status_is_recognised(self):
        body = "- verify: test\n- status: planned\n"
        self.assertTrue(re.search(r"^\s*-?\s*status:\s*planned\b", body, re.M))


class Verify(unittest.TestCase):
    TABLE = "| install | npm ci |\n| lint | ./mvnw -q spotless:check (if configured) |\n| e2e (browser QA) | — |\n" \
            "| type-check / compile | {{CMD_TYPECHECK}} |\n| unit tests | `pytest -q` |\n"

    def test_unset_commands_are_skipped(self):
        self.assertEqual(ci.project_command(self.TABLE, "install"), "npm ci")
        self.assertEqual(ci.project_command(self.TABLE, "lint"), "")
        self.assertEqual(ci.project_command(self.TABLE, "type-check / compile"), "")
        self.assertEqual(ci.project_command(self.TABLE, "e2e (browser QA)"), "")
        self.assertEqual(ci.project_command(self.TABLE, "unit tests"), "pytest -q")


class Stack(Tmp):
    def test_detect_monorepo(self):
        (self.dir / "web").mkdir()
        (self.dir / "web/package.json").write_text('{"dependencies": {"react": "19"}, "devDependencies": {"typescript": "5"}}')
        (self.dir / "api").mkdir()
        (self.dir / "api/go.mod").write_text("module x\n")
        found = {f["dir"]: f for f in stack.detect(self.dir)}
        self.assertEqual(found["web"]["stack"], "react-ts")
        self.assertEqual((found["api"]["stack"], found["api"]["detected"]), ("generic", "go"))
        self.assertIn('--cmd generic:test="go test ./..."', stack.suggestion(list(found.values())))

    def test_detect_empty_repository_asks(self):
        self.assertEqual(stack.detect(self.dir), [])
        self.assertIn("ask the developer", stack.suggestion([]))

    def test_single_stack_in_a_folder_runs_there(self):
        dirs = stack.stack_dirs(["generic"], ["generic=svc"])
        cmds = stack.commands(["generic"], dirs, stack.stack_commands(["generic"], ["test=go test ./..."]))
        self.assertEqual(cmds["test"], "(cd svc && go test ./...)")

    def test_cmd_override_and_validation(self):
        cmds = stack.stack_commands(["generic"], ["test=go test ./..."])
        self.assertEqual(cmds["generic"]["test"], "go test ./...")
        with self.assertRaises(SystemExit):
            stack.stack_commands(["generic"], ["tests=x"])

    def test_apply_fills_charter_and_ci(self):
        (self.dir / ".ai").mkdir()
        (self.dir / ".ai/stacks").mkdir()
        (self.dir / ".github/workflows").mkdir(parents=True)
        (self.dir / ".ai/project.md").write_text((TEMPLATE / ".ai/project.md").read_text())
        (self.dir / ".github/workflows/agents.yml").write_text((TEMPLATE / ".github/workflows/agents.yml").read_text())
        with redirect_stdout(io.StringIO()):
            stack.apply(self.dir, ["python"], [], ["test=uv run pytest"])
        charter = (self.dir / ".ai/project.md").read_text()
        self.assertIn("| unit tests | uv run pytest |", charter)
        self.assertIn("- **Stack pack(s):** python", charter)
        workflow = (self.dir / ".github/workflows/agents.yml").read_text()
        self.assertIn("      - uses: astral-sh/setup-uv", workflow)
        self.assertIn("#react-ts", workflow)              # other stacks stay commented


class Init(Tmp):
    def run_init(self, *args: str) -> Path:
        dest = self.dir / "app"
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin"}
        subprocess.run([sys.executable, str(TOOLS / "init.py"), str(dest), "--name", "App", *args],
                       check=True, capture_output=True, env=env)
        return dest

    def test_without_stack_the_stack_stays_to_decide(self):
        dest = self.run_init()
        self.assertIn("{{STACKS}}", (dest / ".ai/project.md").read_text())
        self.assertTrue((dest / ".ai/stacks/react-ts.md").is_file())    # all packs kept for the decision
        mcp = (dest / ".ai/mcp.yaml").read_text()
        self.assertRegex(mcp, r"graphify-reference:\n(?:    .*\n)*?    enabled: false")

    def test_generic_stack_on_gitlab(self):
        dest = self.run_init("--stack", "generic", "--cmd", "test=go test ./...", "--forge", "gitlab",
                             "--isolation", "per-tenant", "--design", "design-example")
        charter = (dest / ".ai/project.md").read_text()
        self.assertIn("`design-example`", charter)
        self.assertTrue((dest / ".claude/skills/design-example/SKILL.md").is_file())
        self.assertIn("| unit tests | go test ./... |", charter)
        self.assertIn("per tenant", charter)
        self.assertTrue((dest / ".gitlab-ci.yml").is_file())
        self.assertTrue((dest / ".gitlab/CODEOWNERS").is_file())
        self.assertFalse((dest / ".github/workflows").exists())
        self.assertFalse((dest / ".ai/stacks/react-ts.md").exists())
        sync = subprocess.run([sys.executable, "tools/agents_sync.py", "--check"], cwd=dest, capture_output=True)
        self.assertEqual(sync.returncode, 0)

    def test_disable_server_touches_one_block(self):
        text = "servers:\n  a:\n    enabled: true\n\n  b:\n    enabled: true\n"
        self.assertEqual(init.disable_server(text, "a"), "servers:\n  a:\n    enabled: false\n\n  b:\n    enabled: true\n")


class Discover(Tmp):
    def test_facts_of_any_stack_without_secrets(self):
        (self.dir / "api").mkdir()
        (self.dir / "api/go.mod").write_text("module x\nrequire github.com/gin-gonic/gin v1.10.0\n")
        (self.dir / "api/main.go").write_text("package main\n")
        (self.dir / "docker-compose.yml").write_text("services:\n  db:\n    image: postgres:16\n")
        (self.dir / ".env.example").write_text("DATABASE_URL=postgres://u:p@h/db\n")
        (self.dir / ".env").write_text("SECRET_TOKEN=abc\n")
        (self.dir / ".venv-odd").mkdir()
        (self.dir / ".venv-odd/pyvenv.cfg").write_text("home=/usr\n")
        (self.dir / "env").mkdir()
        (self.dir / "env/pyvenv.cfg").write_text("home=/usr\n")
        (self.dir / "env/lib.py").write_text("x = 1\n")
        facts = discover.discover(self.dir)
        self.assertEqual(facts["kind"], "code")
        self.assertEqual(facts["languages"], {"Go": 1})
        self.assertIn("Gin", [n["name"] for n in facts["notable"]])
        self.assertIn("postgres", [s["image"] for s in facts["compose_services"]])
        self.assertEqual([e["name"] for e in facts["env_names"]], ["DATABASE_URL"])
        self.assertNotIn("abc", json.dumps(facts))
        self.assertNotIn("u:p", json.dumps(facts))

    def test_word_match_avoids_false_frameworks(self):
        (self.dir / "requirements.txt").write_text("guardrails-ai\nexporter\n")
        self.assertEqual(discover.discover(self.dir)["notable"], [])

    def test_empty_repository(self):
        facts = discover.discover(self.dir)
        self.assertEqual(facts["kind"], "empty")
        self.assertIn("greenfield", discover.markdown(facts))


class Adopt(Tmp):
    def test_adopt_keeps_every_file_of_the_repository(self):
        repo = self.dir / "repo"
        repo.mkdir()
        (repo / "AGENTS.md").write_text("# Our rules\n- Always use type hints.\n")
        (repo / ".gitignore").write_text(".env\n")
        (repo / "docs").mkdir()
        (repo / "docs/HOW-IT-WORKS.md").write_text("our own doc\n")
        with redirect_stdout(io.StringIO()):
            report = init.adopt_copy(repo)
        self.assertEqual((repo / "docs/discovery/existing-AGENTS.md").read_text(), "# Our rules\n- Always use type hints.\n")
        self.assertIn("agentic project", (repo / "AGENTS.md").read_text())
        self.assertTrue((repo / ".gitignore").read_text().startswith(".env\n"))
        self.assertIn(".claude/worktrees/", (repo / ".gitignore").read_text())
        self.assertEqual((repo / "docs/HOW-IT-WORKS.md").read_text(), "our own doc\n")
        self.assertIn("docs/HOW-IT-WORKS.md", report["kept (template version not installed)"])
        self.assertTrue((repo / "tools/gate.py").is_file())
        self.assertFalse((repo / "TEMPLATE-CHANGELOG.md").exists())


class Metrics(Tmp):
    def test_row_and_summary(self):
        folder = self.dir / "2026-11-03-x"
        folder.mkdir()
        approved(folder, PLAN.replace("status: approved", "status: done"))
        (folder / "metrics.yaml").write_text(
            "rejects: {plan_critic: 0, qa: 1, review: 0}\nretries: 1\nhuman: {minutes: 40, interventions: 1}\n"
            "cost: {usd: 2.5}\noutcome: accepted\n")
        (folder / "learnings.md").write_text("RESUMED 2026-11-03: at T2, state clean\n")
        fix = self.dir / "2026-11-05-fix"
        fix.mkdir()
        write(fix, "---\nstatus: draft\ntrack: short\nfixes: 2026-11-03-x\n---\n")
        rows = metrics.rows_for([folder, fix], None)
        row = rows[0]
        self.assertEqual((row["tasks"], row["parallel_waves"], row["resumes"]), (2, 1, 1))
        self.assertEqual((row["rework_per_task"], row["escaped_defects"]), (1.0, 1))
        self.assertEqual(row["agents"], "flow-implementer, flow-ui")
        summary = dict(metrics.summary(rows))
        self.assertEqual(summary["accepted rate"], "100 %")
        self.assertEqual(summary["human minutes per accepted task"], "20")
        self.assertEqual(summary["cost per accepted task (USD)"], "1.25")
        json.dumps(rows, default=str)


if __name__ == "__main__":
    unittest.main()


class Design(Tmp):
    """Design-system skills: chosen in .ai/design.yaml, generated only when selected."""

    def project(self) -> Path:
        dest = self.dir / "p"
        for part in (".ai", "tools"):
            shutil.copytree(TEMPLATE / part, dest / part, ignore=shutil.ignore_patterns("__pycache__"))
        return dest

    def sync(self, dest: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "tools/agents_sync.py", *args], cwd=dest, capture_output=True, text=True)

    def test_unselected_design_skill_is_not_generated(self):
        dest = self.project()
        self.assertEqual(self.sync(dest).returncode, 0)
        self.assertFalse((dest / ".claude/skills/design-example").exists())
        self.assertNotIn("design-example", (dest / ".claude/agents/flow-ui.md").read_text())

    def test_selected_skill_goes_to_its_roles_only(self):
        dest = self.project()
        out = subprocess.run([sys.executable, "tools/design.py", "use", "design-example"], cwd=dest,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertTrue((dest / ".claude/skills/design-example/references/tokens.md").is_file())
        self.assertIn("design-example", (dest / ".claude/agents/flow-ui.md").read_text())
        self.assertIn("design-example", (dest / ".opencode/agents/flow-reviewer.md").read_text())
        self.assertNotIn("design-example", (dest / ".claude/agents/flow-implementer.md").read_text())
        subprocess.run([sys.executable, "tools/design.py", "use"], cwd=dest, capture_output=True, check=True)
        self.assertFalse((dest / ".claude/skills/design-example").exists())

    def test_new_skill_and_unknown_name(self):
        dest = self.project()
        sys.path.insert(0, str(dest / "tools"))
        import design
        target = design.new(dest, "design-house", "design-example")
        self.assertIn("name: design-house", (target / "SKILL.md").read_text())
        with self.assertRaises(SystemExit):
            design.new(dest, "house", "design-example")
        with self.assertRaises(SystemExit):
            design.set_use(dest, ["design-missing"])
        (dest / ".ai/design.yaml").write_text("use: [design-missing]\n")
        self.assertNotEqual(self.sync(dest).returncode, 0)


class Effort(Tmp):
    """Effort per category: written into the agents of each tool, never left to the session or the model."""

    project, sync = Design.project, Design.sync

    def front_matter(self, path: Path) -> dict:
        return agents_sync.split_front_matter(path.read_text(), path)[0]

    def edit_llm(self, dest: Path, change) -> None:
        path = dest / ".ai/llm.yaml"
        llm = yaml.safe_load(path.read_text())
        change(llm)
        path.write_text(yaml.safe_dump(llm, sort_keys=False))

    def set_effort(self, dest: Path, category: str, value: str | None) -> None:
        def change(llm):
            llm["categories"][category].pop("effort", None)
            if value:
                llm["categories"][category]["effort"] = value
        self.edit_llm(dest, change)

    def test_every_template_agent_and_command_states_its_effort(self):
        dest = self.project()
        self.assertEqual(self.sync(dest).returncode, 0)
        files = [*(dest / ".claude/agents").glob("*.md"), *(dest / ".claude/commands").glob("*.md")]
        self.assertTrue(files)
        self.assertEqual([f.name for f in files if self.front_matter(f).get("effort") not in effort.EFFORTS], [])

    def test_effort_follows_the_category_of_the_variant(self):
        dest = self.project()
        self.set_effort(dest, "quick", "low")
        self.set_effort(dest, "reasoning", "high")
        self.set_effort(dest, "standard", "medium")
        self.assertEqual(self.sync(dest).returncode, 0)
        for name, level in (("agents/flow-implementer", "medium"), ("agents/flow-implementer-quick", "low"),
                            ("agents/flow-implementer-reasoning", "high"), ("agents/flow-reviewer", "high"),
                            ("commands/flow-run", "high")):
            self.assertEqual(self.front_matter(dest / f".claude/{name}.md")["effort"], level, name)
        self.assertNotIn("effort", self.front_matter(dest / ".opencode/agents/flow-reviewer.md"))  # `variant` there

    def test_opencode_gets_a_level_the_model_accepts(self):
        dest = self.project()
        self.edit_llm(dest, lambda llm: llm["providers"]["opencode-go"].update(
            efforts={"glm-5.3": ["low", "high"], "kimi-k3": ["max", "low", "high"]}, declare_efforts=["kimi-k3"]))
        for category, level in (("reasoning", "medium"), ("architecture", "max"), ("standard", "low")):
            self.set_effort(dest, category, level)
        self.assertEqual(self.sync(dest).returncode, 0)
        for name, variant in (("flow-reviewer", "high"),        # no medium: the next one up
                              ("flow-architect", "high"),       # nothing above: the highest
                              ("flow-implementer", "low"),
                              ("flow-explorer", None)):         # levels of glm-5.3-flash not declared here
            self.assertEqual(self.front_matter(dest / f".opencode/agents/{name}.md").get("variant"), variant, name)
        models = json.loads((dest / "opencode.json").read_text())["provider"]["opencode-go"]["models"]
        self.assertEqual(models, {"kimi-k3": {"variants": {v: {"reasoningEffort": v} for v in ("low", "high", "max")}}})
        self.edit_llm(dest, lambda llm: llm["providers"]["opencode-go"].update(efforts={"glm-5.3": ["ultra"]}))
        out = self.sync(dest)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("ultra", out.stderr)

    def test_codex_agents_carry_model_and_effort_and_are_named_by_the_skills(self):
        dest = self.project()
        self.set_effort(dest, "quick", "low")
        self.assertEqual(self.sync(dest).returncode, 0)
        agents = {f.stem: tomllib.loads(f.read_text()) for f in (dest / ".codex/agents").glob("*.toml")}
        self.assertNotIn("flow-lead", agents)  # the session plays the lead
        for name, agent in agents.items():
            self.assertEqual(agent["name"], name)
            self.assertLessEqual(set(agent), {"name", "description", "model", "model_reasoning_effort",
                                              "developer_instructions"})  # Codex refuses unknown fields
            self.assertIn(agent["model_reasoning_effort"], effort.EFFORTS)
        self.assertEqual(agents["flow-implementer-quick"]["model_reasoning_effort"], "low")
        self.assertIn(".claude/skills/flow-evidence/SKILL.md", agents["flow-implementer"]["developer_instructions"])
        skill = (dest / ".agents/skills/flow-run/SKILL.md").read_text()
        self.assertEqual({name for name in agents if f"| `{name}` |" in skill}, set(agents))
        self.assertIn('fork_turns: "none"', skill)

    def test_generator_can_be_imported_by_its_path(self):
        code = ("import importlib.util, sys; s = importlib.util.spec_from_file_location('x', sys.argv[1]); "
                "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); print(m.resolve_chain.__name__)")
        out = subprocess.run([sys.executable, "-c", code, str(TOOLS / "agents_sync.py")], cwd=self.dir,
                             capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "resolve_chain", out.stderr)

    def test_codex_instructions_survive_toml_quoting(self):
        text = 'a \\d+ "quoted" """triple""" \\\n end"\n'
        agent = codex_files.agent_file({"name": "flow-x", "model": "m", "effort": None}, 'say "hi" — é', text, "src")
        self.assertEqual(tomllib.loads(agent), {"name": "flow-x", "description": 'say "hi" — é', "model": "m",
                                                "developer_instructions": text})

    def test_codex_folder_keeps_the_agents_of_the_developer(self):
        dest = self.project()
        (dest / ".codex/agents").mkdir(parents=True)
        (dest / ".codex/agents/mine.toml").write_text('name = "mine"\n')
        (dest / ".codex/agents/flow-old.toml").write_text('name = "flow-old"\n')
        self.assertEqual(self.sync(dest).returncode, 0)
        self.assertTrue((dest / ".codex/agents/mine.toml").is_file())
        self.assertFalse((dest / ".codex/agents/flow-old.toml").exists())
        self.assertEqual(self.sync(dest, "--check").returncode, 0)

    def test_older_llm_yaml_still_generates(self):
        dest = self.project()

        def older(llm):
            llm["use"].pop("codex")
            for provider in llm["providers"].values():
                provider.pop("efforts", None)
                provider.pop("declare_efforts", None)
        self.edit_llm(dest, older)
        self.assertEqual(self.sync(dest).returncode, 0)
        self.assertFalse((dest / ".codex/agents").exists())
        self.assertNotIn("spawn_agent", (dest / ".agents/skills/flow-run/SKILL.md").read_text())
        self.assertNotIn("variant", self.front_matter(dest / ".opencode/agents/flow-reviewer.md"))
        self.assertNotIn("provider", json.loads((dest / "opencode.json").read_text()))
        self.assertEqual(self.front_matter(dest / ".claude/agents/flow-reviewer.md")["effort"], "medium")

    def test_category_without_effort_writes_none_and_unknown_level_is_refused(self):
        dest = self.project()
        self.set_effort(dest, "reasoning", None)
        self.assertEqual(self.sync(dest).returncode, 0)
        self.assertNotIn("effort", self.front_matter(dest / ".claude/agents/flow-reviewer.md"))
        self.set_effort(dest, "reasoning", "extreme")
        out = self.sync(dest)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("extreme", out.stderr)


class Doctor(Tmp):
    def test_docker_context_needs_a_dockerignore_that_skips_agent_folders(self):
        self.assertIsNone(doctor.docker_context(self.dir))  # no Dockerfile: nothing to check
        (self.dir / "Dockerfile").write_text("FROM node\n")
        level, text = doctor.docker_context(self.dir)
        self.assertEqual(level, doctor.WARN)
        self.assertIn(".claude", text)
        (self.dir / ".dockerignore").write_text("node_modules\n.next\n")
        self.assertEqual(doctor.docker_context(self.dir)[0], doctor.WARN)
        (self.dir / ".dockerignore").write_text("# agents\n.claude\n.git\n")
        self.assertEqual(doctor.docker_context(self.dir)[0], doctor.OK)
        (self.dir / ".dockerignore").write_text("/.claude/worktrees/\n**/.git\n")
        self.assertEqual(doctor.docker_context(self.dir)[0], doctor.OK)

    def test_docker_context_finds_a_dockerfile_one_folder_down(self):
        (self.dir / "backend").mkdir()
        (self.dir / "backend/Dockerfile").write_text("FROM python\n")
        self.assertEqual(doctor.docker_context(self.dir)[0], doctor.WARN)

    def test_agent_worktrees_warn_when_they_pile_up(self):
        self.assertIsNone(doctor.agent_worktrees(self.dir))
        base = self.dir / ".claude/worktrees"
        for index in range(2):
            (base / f"agent-{index}").mkdir(parents=True)
            (base / f"agent-{index}/file").write_text("x" * 1000)
        level, text = doctor.agent_worktrees(self.dir)
        self.assertEqual(level, doctor.OK)
        self.assertIn("2 in .claude/worktrees", text)
        for index in range(2, doctor.WORKTREES_WARN_COUNT + 1):
            (base / f"agent-{index}").mkdir()
        self.assertEqual(doctor.agent_worktrees(self.dir)[0], doctor.WARN)

    def test_agent_worktrees_warn_when_heavy_and_ignore_symlinked_folders(self):
        heavy = self.dir / ".claude/worktrees/agent-a"
        heavy.mkdir(parents=True)
        (heavy / "node_modules").symlink_to(self.dir)  # a symlink to a big folder is not counted
        self.assertEqual(doctor.agent_worktrees(self.dir)[0], doctor.OK)
        original = doctor.WORKTREES_WARN_BYTES
        doctor.WORKTREES_WARN_BYTES = 10
        try:
            (heavy / "big").write_text("x" * 100)
            self.assertEqual(doctor.agent_worktrees(self.dir)[0], doctor.WARN)
        finally:
            doctor.WORKTREES_WARN_BYTES = original
