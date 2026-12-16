---
status: draft          # draft | approved | done — set by `gate.py approve` (developer), done at close
track: normal          # short | normal | sensitive — by risk, not by size (.ai/workflow/lifecycle.md#tracks)
spec: ./spec.md        # sensitive track only
base: <git ref the work starts from>
# fixes: <plan folder>   # when this work fixes a defect delivered by an earlier plan (escaped defect)
---

# Plan — <Title>

## TL;DR

<3–5 lines: the approach, the deliverables, the critical path. Why this track, in one line.>

## Acceptance criteria

<!-- short and normal tracks: the criteria live here. sensitive track: "See spec.md". -->
- [ ] AC1 — Given <state>, when <action>, then <observable result>.

## Mockups

<!-- Same as in spec.md (skill `flow-mockup`): `- Mockups: no` by default; `yes` + one line per screen
     when the developer validated mockups. Sensitive track: they are declared in spec.md. -->
- Mockups: no

## Durable rules

<!-- Rules of docs/specs/<scope>/rules.md this work adds, changes or removes — or "none".
     The change to rules.md is part of the diff and is reviewed by the code owners. -->
- R-<SCOPE>-<nnn> — added | changed | removed — <one line>

## ADR impact

| ADR / guardrail | Applies? | How the plan complies |
|---|---|---|
| Dependency direction (`guardrails.md`) | | |
| Data ownership | | |
| Public contracts (API, events) | | |
| Third-party boundary | | |
| Project ADRs (`docs/adr/`) | | |

**Call graph of the change** — <caller → callee (sync/async)>, one line each.
Applying an ADR is normal work; changing or departing from one is the sensitive track.

## Must NOT (guardrails)

- <file, module, contract or behaviour that must not change>

## Verification strategy

- **Tests:** <unit / integration / component — where; tests cite the R-… rules they prove>
- **Negative cases (sensitive):** <forbidden, invalid input, other tenant's / user's data if the project isolates — server-side>
- **QA scenarios:** <manual or scripted, who runs them>
- **Commands:** <from .ai/project.md>

## Tasks

<!-- Files:  every file the task writes (tests included). Globs allowed.
     Shared: shared elements the task CHANGES — API signature, DTO/type, utility, event contract,
             migration, lockfile. Find them with the code graph (skill flow-codegraph).
     Uses:   shared elements it only uses. They stay frozen during the wave.
     Pitfalls: what the implementer must know to avoid a wrong first attempt — the official doc page
             of the installed version for a library it uses, a known gotcha, exact error codes or
             bounds not obvious from the criteria. "—" when there is none; never filler.
     Keep each list on ONE line (`- Files: \`a\`, \`b\``); a continuation line must start with a backtick.
     Two tasks of one wave never share a file or a Shared element (G3). A shared element changes
     first, in an earlier wave, by one task. Execution adds "- Done:" and "- Extra files:" lines. -->

### Wave 1 — <name>

- [ ] **T1 — <title>** · agent: `flow-implementer` · category: standard · depends on: —
  - Files: `<path>`, `<test path>`
  - Shared: `<element changed>` or —
  - Uses: `<element used>` or —
  - Reference to imitate: `<path>`
  - Pitfalls: <official doc page, known gotcha, exact error codes/bounds> or —
  - Acceptance: <AC ids + specifics>
  - Verify: `<command>` → <expected>
  - Evidence: `evidence/T1-<slug>.md`

### Wave 2 — <name>

- [ ] **T2 — <title>** · agent: `flow-ui` · category: visual · depends on: T1
  - …

### Dependency matrix

| Task | Depends on | Shared changed | Blocks |
|---|---|---|---|

Critical path: T1 → T2 → final review

## Final review

<!-- short / normal: one flow-reviewer pass on the four axes → reviews/final.md
     sensitive: four separate passes F1–F4 → reviews/F1.md … F4.md -->
- [ ] **F — Final review (4 axes)** · `flow-reviewer` · `reviews/final.md`

## Commit strategy

- One commit per task: `feat(<scope>): <message>`, recorded on the task's `- Done:` line.
