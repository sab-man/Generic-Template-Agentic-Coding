# Lifecycle of a work item

```
/flow-spec  →  spec.md (sensitive) or criteria in plan.md   →  developer: gate.py approve
/flow-plan  →  plan.md (+ plan-critic: sensitive, or on request)  →  developer: gate.py approve
/flow-run   →  waves of tasks, each [x] + Done commit + evidence/  →  final review
/flow-review→  developer reads the PR (diff + plan + evidence + CI)  →  merge
/flow-close →  status: done, durable rules promoted, rex.md when it is worth it
```

## Starting a project

Once per repository, new or existing, before the first work item: `/flow-start` (guide:
`docs/NEW-PROJECT.md`, skill `flow-discovery`). The template is technology-agnostic: it discovers,
proposes and asks; the developer validates and decides.

1. **Sources** — this repository and git always; with the developer's ok: other folders, sibling
   repositories, the tracker (Jira / Confluence, GitHub / GitLab issues) through the optional
   discovery servers of `.ai/mcp.yaml`, read-only.
2. **Discover, then validate** — `tools/discover.py` (facts of any stack) and `tools/stack.py detect`
   (commands), plus the sources → `docs/discovery/README.md`, each finding with its source; the
   developer confirms or corrects it group by group, then answers what the sources could not say:
   the stack first (versions, legacy, constraints), then the functional scope. No stack (greenfield):
   functional brief first, then two or three stack options proposed by `flow-architect`.
   `tools/stack.py apply` writes the commands and the CI toolchain; a stack without a pack gets one
   from `.ai/stacks/generic.md`. Charter (`.ai/project.md`) and guardrails follow.
3. **First ADRs** — one per expensive-to-reverse choice (stack, architecture style, persistence, auth,
   hosting), drafted by `flow-architect`, accepted by the developer.
4. **References** — existing code: list in `.ai/references/README.md` the files that show the way.
   Greenfield: the **walking skeleton** (`templates/plan-skeleton.md`, track `normal`) builds the
   thinnest end-to-end slice, green in CI, and registers its files as the references. It is the only
   plan whose tasks may have no reference to imitate.
5. **Pilot** — the next 3 to 5 work items are the pilot: measured (`metrics.yaml`, `tools/metrics.py`),
   then reviewed together in a REX to decide what to keep (`docs/METRICS.md`).

## Tracks

The track is chosen by **impact and uncertainty, not by the number of lines**. The planner proposes
it with a one-line reason; the developer approves it with the plan (it is part of the approval).
Work that turns out riskier moves up a track, with one line in `decisions.md`, and is re-approved.

| Track | When | What it takes |
|---|---|---|
| `short` | Local, clear, reversible fix; no rule, contract or permission touched | `plan.md` only (problem, change, verification, AC); tasks optional; one review pass; no REX |
| `normal` | Ordinary feature, well-understood scope | Criteria in `plan.md` (no `spec.md` needed); plan-critic when the planner or the developer has a doubt; one review pass on the four axes (`reviews/final.md`); REX only if something is worth keeping |
| `sensitive` | Permissions, data isolation (tenant, user), personal data, migrations, public API or event contract, critical concurrency, **changing or departing from an ADR** | `spec.md` approved, plan-critic, negative and integration tests, four separate review passes F1–F4, REX |

Applying an accepted ADR is normal work. `short_path: true` (older plans) means `track: short`.
Complexity is not risk: a hard algorithm with no sensitive impact is `normal` with a `reasoning`
task category (a stronger model), not `sensitive`.

## Files of a plan

`docs/plans/<YYYY-MM-DD>-<slug>/` — create only what the track needs.

| File | Track | Written by | Content |
|---|---|---|---|
| `plan.md` | all | planner | track, criteria (short/normal), durable rules, ADR impact, Must NOT, tasks, waves; `fixes:` when it fixes an earlier plan |
| `docs/discovery/README.md` | once, `/flow-start` | lead + explorer, validated by the developer | what the project is, each finding with its source and status (not a plan folder file) |
| `metrics.yaml` | all | lead (counters), developer (time, cost, outcome at close) | measures of the work item (`docs/METRICS.md`) |
| `spec.md` | sensitive | planner + developer | intent, rules, data, acceptance criteria, durable rules, out of scope |
| `mockups/` | when the developer accepts mockups (UI/UX) | planner + developer | one static HTML file per screen (`s<n>-<slug>.html`), validated with the developer; part of the spec, covered by the approval hash (`flow-mockup`) |
| `decisions.md` | when a choice is made | lead, architect | small decisions; links to ADRs for the big ones |
| `learnings.md` | when there is one | lead only (subagents report in their evidence, "Learnings") | durable findings: conventions, gotchas, root causes; `PAUSED:` line |
| `evidence/` | all | implementer, ui, qa, lead | one file per task (`T<n>-<slug>.md`), one per parallel wave (`W<n>-integration.md`) |
| `reviews/` | all | lead (from read-only agents) | `final.md`, or `plan-critic.md` + `F1.md`…`F4.md` (sensitive) |
| `rex.md` | sensitive; others on incident or repeated difficulty | lead + developer | what worked, what did not, template changes proposed |

`docs/plans/.active` contains the folder name of the plan in progress (one line). `/flow-run` sets
it, `/flow-close` clears it. Plans are **committed with the code**: the PR shows criteria, plan,
evidence and reviews next to the diff.

## Specs that outlive the plan

`docs/specs/<scope>/rules.md` holds the durable rules (`R-<SCOPE>-<nnn>`), the desired behaviour
maintained after delivery. A plan lists the rules it adds, changes or removes, and updates
`rules.md` in the same PR; tests cite the rule IDs they prove; CI fails on a rule without a test.
An agent may propose a rule change in the plan; it never edits a rule to make its code pass.
A rule agreed for a later plan is written with `status: planned`: listed by CI, no test required until
the plan that delivers it removes that line.
A retro-spec (`docs/specs/<scope>/README.md`) describes observed behaviour — a historical bug does
not become a rule unless the developer accepts it.

## Waves and parallelism

A wave is a set of tasks that are independent **by contract, not only by file**: two tasks in
different files can still collide on an API, a DTO, a utility, an event, a migration or the lockfile.

1. Each task declares `Files` (what it writes), `Shared` (shared elements it changes) and `Uses`
   (shared elements it only uses). The planner finds them with the code graph; plan-critic checks them.
2. A shared element changes **first**, in an earlier wave, by one task. During the next wave it is
   frozen: tasks may use it, none changes it. Migrations, lockfiles and global generation are serialised.
3. G3 refuses a wave whose tasks overlap on a file or a `Shared` element.
4. Parallel writes run isolated: in Claude Code each task of a parallel wave runs in its own
   worktree (`isolation: worktree`) and the lead integrates them in task order. Without isolation
   (OpenCode, Copilot), tasks of a wave run one after the other.
   Each worktree is removed (with its branch) once the lead has integrated and verified its task: finished
   worktrees are dead weight (about 1 GB each) and, without a `.dockerignore`, end up in the image build context.
   `python3 tools/clean.py` does it and keeps any worktree that still holds work.
5. After each wave with two tasks or more: build and tests on the recomposed state, recorded in
   `evidence/W<n>-integration.md`, before the next wave.
6. A task that discovers it must change an undeclared shared element stops and tells the lead, who
   moves the change to its own task in a later wave (a material change: re-approval). A local extra
   file is fine: `- Extra files: \`path\` — reason` under the task. When coordination costs more than
   it saves, run sequentially.

Typical shape: 1. Foundations (contracts, migrations, DTOs, shared utilities) · 2. Features ·
3. Hardening (tests, QA, docs) · final review.

## Continuation and resume

A `/flow-run` session does not stop while the active plan has open tasks or missing evidence
(Claude Code: `Stop` hook; OpenCode: the lead's own rule). It does stop — and hands over to the
developer — when an approval gate fails, when nothing progressed since the last continuation, after
5 continuations, or when the lead writes `PAUSED: <reason>` as the first line of `learnings.md`
(business ambiguity, blocked, budget reached).

Resuming (`/flow-run` again, any tool, any model) starts from the files, not from a chat history:
`plan.md` (ticks, `Done` lines), `decisions.md`, `learnings.md`, then `git status` and `git log`.
A task that is open but has changes in the working tree is inspected first — finished, then
verified; or reset by the developer — never redone blindly.

## Handover between tools

Another tool or model may take over (usage limit, preference): Claude Code, OpenCode and Codex all
resume from the files. Before leaving, the lead writes in `learnings.md`:

`HANDOFF <date> → <tool> (/flow-run): <HEAD>, state <clean|partial>, task <T>, partial files <list>, checks run <list>, owner <who continues>`

and does not start a second tool in parallel on the same tree (tools without worktree isolation share it).
The next session reads that line, then follows "Continuation and resume": inspect, finish, verify.

## Tooling and unrelated changes

Maintenance of `tools/`, `.ai/` or CI is delivered on its own branch or declared as a task of the
plan; slipping it into a feature branch makes G5 report files outside the task scope and prevents
rewriting the history cleanly. Files a developer keeps locally modified (for example `.gitattributes`)
stay out of every task commit.

## Commits and PR

- Branch `feat/<slug>` or `fix/<slug>`; **one commit per task**, conventional message, recorded on
  the task's `- Done: <hash> · evidence/T<n>-….md` line (G5 checks the files it touched).
- PR description = link to the plan folder + gate status (`python3 tools/gate.py <plan>`).
- CI runs the plan gates, the rule/test link, the test guard and the project build and tests on
  the merge commit; with branch protection, a red check blocks the merge.
- CI unavailable (quota, outage): the developer may accept a local run as a fallback — see "Local CI
  fallback" in `gates.md`. It is a recorded decision, never the default.
