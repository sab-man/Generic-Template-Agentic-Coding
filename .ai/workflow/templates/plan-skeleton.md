---
status: draft          # draft | approved | done — set by `gate.py approve` (developer), done at close
track: normal          # a walking skeleton creates the references; `sensitive` if it already carries auth or personal data
base: main
---

# Plan — Walking skeleton

## TL;DR

The thinnest end-to-end slice of the product that runs, is tested and is deployed by CI: one real
use case through every layer the project will have. Its files become the **references** every later
task imitates (`.ai/references/README.md`). No feature beyond that slice.

## Acceptance criteria

- [ ] AC1 — Given a fresh clone, when the developer runs the install and run commands of
  `.ai/project.md`, then the application starts locally with no manual step beyond documented env vars.
- [ ] AC2 — Given the first use case (<!-- named by the developer at /flow-start -->), when it is
  exercised end to end (e.g. a screen calls an endpoint that reads and writes the store), then the
  expected result is observable and covered by at least one automated test.
- [ ] AC3 — Given a pull request, when CI runs, then `tools/ci.py verify` runs install, lint,
  type-check, build and unit tests, and the required check is green.
- [ ] AC4 — Given the first durable rule of the project, when CI runs `tools/ci.py rules`, then that
  rule is cited by a test (`R-CORE-001` in `docs/specs/core/rules.md`).
- [ ] AC5 — Given `.ai/references/README.md`, when a planner looks for a reference, then each concern
  the skeleton covered (entry point, domain logic, persistence, screen, unit test, integration test)
  points to a real file of this repository.

## Durable rules

- R-CORE-001 — added — the first business rule the use case enforces (write it with the developer).

## ADR impact

| ADR / guardrail | Applies? | How the plan complies |
|---|---|---|
| Dependency direction (`guardrails.md`) | yes | the skeleton lays out the layers exactly as `guardrails.md` describes |
| Stack ADR(s) from `/flow-start` | yes | the scaffolding follows them; any deviation stops the work (new ADR) |
| Data ownership | yes | one owner for the first table / collection, its migration ships with it |
| Public contracts (API, events) | if the slice exposes one | naming convention fixed here, once (`flow-api-contract`) |
| Third-party boundary | if any | one adapter, no direct calls from the domain |

**Call graph of the change** — entry point (screen / CLI / route) → application service → domain → repository (sync).

## Must NOT (guardrails)

- No feature beyond the first use case; no speculative abstraction, no plugin system.
- No dependency that is not justified in the stack ADR or in this plan.
- No secret in the repository; configuration from the environment only.

## Verification strategy

- **Tests:** one unit test per layer touched, one integration test of the slice, citing R-CORE-001.
- **QA scenarios:** run the slice locally from a fresh clone, following the README only.
- **Commands:** those of `.ai/project.md`, then `python3 tools/ci.py verify`.

## Tasks

<!-- Adapt to the stack: rename, merge or drop tasks, keep the waves. A task of this plan may say
     "Reference to imitate: none — creates the reference (stack pack baseline)"; only a walking
     skeleton may. Each list on ONE line. -->

### Wave 1 — Foundations

- [ ] **T1 — Scaffold, toolchain and commands** · agent: `flow-implementer` · category: standard · depends on: —
  - Files: `*` (project scaffold: build file, lockfile, lint / format / type-check config, `src/`, `tests/`)
  - Shared: build file, lockfile
  - Uses: —
  - Reference to imitate: none — creates the reference (stack pack baseline in `.ai/stacks/`)
  - Acceptance: AC1, AC3 (commands of `.ai/project.md` all run, even on an empty test suite)
  - Verify: `python3 tools/ci.py verify` → exit 0
  - Evidence: `evidence/T1-scaffold.md`

### Wave 2 — The slice

- [ ] **T2 — Domain, persistence and entry point of the first use case** · agent: `flow-implementer` · category: standard · depends on: T1
  - Files: `src/**`, `tests/**`, `docs/specs/core/rules.md`
  - Shared: first schema / migration
  - Uses: build file
  - Reference to imitate: none — creates the reference (guardrails layers)
  - Acceptance: AC2, AC4
  - Verify: unit-test command of `.ai/project.md` → tests citing R-CORE-001 pass
  - Evidence: `evidence/T2-slice.md`

### Wave 3 — Hardening and references

- [ ] **T3 — Integration test, README, references** · agent: `flow-qa` · category: standard · depends on: T2
  - Files: `tests/**`, `README.md`, `.ai/references/README.md`
  - Shared: —
  - Uses: the slice of T2
  - Reference to imitate: none — registers the references
  - Acceptance: AC1, AC2, AC5
  - Verify: fresh clone → install → run → integration test green; every row of `.ai/references/README.md` points to an existing file
  - Evidence: `evidence/T3-references.md`

### Dependency matrix

| Task | Depends on | Shared changed | Blocks |
|---|---|---|---|
| T1 | — | build file, lockfile | T2 |
| T2 | T1 | first schema / migration | T3 |
| T3 | T2 | — | final review |

Critical path: T1 → T2 → T3 → final review

## Final review

- [ ] **F — Final review (4 axes)** · `flow-reviewer` · `reviews/final.md`

## Commit strategy

- One commit per task: `chore(scaffold): …`, `feat(core): …`, `test(core): …`, recorded on the task's `- Done:` line.
