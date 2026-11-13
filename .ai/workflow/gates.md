# Gates

`python3 tools/gate.py docs/plans/<plan> [--stage spec|plan|run|final|close]` checks them
mechanically. CI (`tools/ci.py plans`) runs the stage matching the plan status on every plan a
PR touches, and **fails on a draft plan**. The Claude Code `Stop` hook runs the `final` stage on the
active plan.

| # | Gate | Passes when | short | normal | sensitive |
|---|---|---|---|---|---|
| G1 | Criteria approved | approved `spec.md` with AC1…, no template placeholder left (`<state>`, `<path>`…) | — | AC1… in `plan.md` (or approved `spec.md`) | approved `spec.md` |
| G2 | Plan reviewed | `reviews/plan-critic.md` has `VERDICT: OKAY`; if it ends with `PLAN-HASH: <hash>` (`gate.py hash <plan> plan`), the plan must not have changed since | if present | if present | required |
| G3 | Plan approved | approval valid (see below), `## ADR impact`, no template placeholder in the material sections, task categories known, **waves independent** | ✓ (no ADR section) | ✓ | ✓ |
| G4 | Tasks done | no `- [ ]` task left | ✓ | ✓ | ✓ |
| G5 | Evidence & scope | `evidence/T<n>-*.md` per task, `evidence/W<n>-*.md` per parallel wave, each task's commits touch only its `Files` / `Extra files`, no file written by two tasks of a wave | ✓ | ✓ | ✓ |
| G6 | Final review | `VERDICT: APPROVE` in `reviews/final.md` (short, normal) or `F1.md`…`F4.md` (sensitive) | ✓ | ✓ | ✓ |
| G7 | Human review | the developer approved the PR | GitHub | GitHub | GitHub + code owners |
| G8 | Closed | `plan.md` `status: done`; `metrics.yaml` with an `outcome`; `rex.md` | status + outcome | status + outcome | status + outcome + REX |

## What each gate proves — and what it does not

| Gate | Proven by | Not proven |
|---|---|---|
| G1, G3 approval | `gate.py approve` records who, when, and a hash of the material sections; the gate recomputes it, so a change to rules, criteria, ADR impact, Must NOT, tasks or track after approval fails | that the developer, and not an agent, ran the command: agents run with the developer's rights. The command is denied to agents (Claude Code, OpenCode) — a guard against mistakes, not against intent. The guarantee of record is G7 |
| G3 waves independent | declared `Files` and `Shared` of two tasks of a wave do not overlap; two migrations or lockfiles never run in parallel | that `Shared` is complete — G5 and the integration build catch what it missed |
| G5 evidence & scope | evidence files exist; each task's commits (`- Done:`) are in the branch and touch only declared files | that the evidence is true: the proof of record is CI on the merge commit |
| G6 final review | a verdict file exists | that the review happened as written: the lead writes it. It is a self-check, not proof |
| G7 human review | GitHub branch protection: required review, code-owner review on the files that steer or check the agents (`.github/CODEOWNERS`), required status check `flow-agents` (the job name of `.github/workflows/agents.yml`). GitLab: protected `main`, "Pipelines must succeed", approval rules and code-owner approval (`.gitlab/CODEOWNERS`) | — configure it once per repository (`python3 tools/doctor.py` checks it on GitHub) |

## Repository checks (CI, every PR — `tools/ci.py`)

| Check | Fails when |
|---|---|
| `agents_sync --check` | generated agent files differ from `.ai/` |
| `plans` | a touched plan is draft or fails its stage |
| `rules` | a `verify: test` rule of `docs/specs/**/rules.md` has no test citing it (rules `status: planned` are exempt), or a test cites an unknown rule; agent worktrees are ignored |
| `guard` | a test file is deleted or a skip marker added, without the label `agentic:tests-reviewed` (warns on control files and on touched files above 500 lines) |
| `verify` | install, lint, type-check, build or unit tests of `.ai/project.md` fail on the merge commit, or no unit-test command is set |

## Approving

The developer, in a terminal (not through an agent):

```bash
python3 tools/gate.py approve docs/plans/<plan> spec    # sensitive track
python3 tools/gate.py approve docs/plans/<plan> plan
```

Material sections are matched by their heading prefix (`## Must NOT (guardrails)` counts as `Must NOT`).
`approve` refuses a file whose material sections still hold template placeholders (`<state>`,
`<path>`, `R-<SCOPE>-<nnn>`…): fill them first.
A typo fix outside the material sections keeps the approval; a material change asks for a new
`approve` — one command, no new review cycle unless the change calls for one.

## Local CI fallback

When CI cannot run (quota, outage), the developer may decide — and record in
`decisions.md` with the date — that a local run stands in for it: the **exact commands** (those of
`.ai/project.md` plus the four `ci.py` checks), the **commit tested**, and their output in
`evidence/`. It is not equivalent to CI on the merge commit: restore the real check as soon as it is
available, and never let an agent decide on its own that the fallback applies.
