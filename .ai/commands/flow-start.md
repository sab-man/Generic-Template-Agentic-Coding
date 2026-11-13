---
description: Start a project (new or existing, any stack) — choose the sources, discover, have me validate, refine the stack and the functional scope with me, propose a stack if there is none, then set up charter, guardrails, ADRs and references
agent: flow-lead
argument-hint: '[what the project is, in one sentence]'
---
Set up this project for agentic work: $ARGUMENTS

Follow the skill `flow-discovery` and `docs/NEW-PROJECT.md`. Ask me decisions **one at a time,
numbered x/N, each with your recommendation**, so that "ok" is a valid answer. You discover and
propose; I validate and decide. Never decide the stack, the architecture or the data isolation alone.

1. **First look** (no question yet): `python3 tools/discover.py` and `python3 tools/stack.py detect`.
   Tell me in 3 lines what kind of repository this is (empty, docs only, existing code; monorepo?).
2. **Sources** — ask me which sources to use besides this repository, with your recommendation from
   what step 1 showed (e.g. issue keys in commits → Jira; a remote on GitHub → its issues; a sibling
   front-end repository; a folder of specs). For each one I accept: enable it in `.ai/mcp.yaml`, run
   `python3 tools/agents_sync.py`, and tell me to restart the tool and sign in if it is remote. Never
   assume a source is connected: check it answers, otherwise record "not consulted".
3. **Discover** — `flow-explorer` on the repository and the local folders (and the other
   repositories with `tools/discover.py <path>`); you query the remote sources (tracker, issues,
   wiki) read-only. Write `docs/discovery/README.md` from `.ai/workflow/templates/discovery.md`:
   every finding with its source and status.
4. **Validate** — show me the findings group by group (stack, architecture, delivery, conventions,
   functional, data) and let me confirm or correct each group. Update the statuses.
5. **Refine the stack** — what the sources could not say: versions to keep, legacy parts, what must
   not change, runtime and hosting, constraints (standards, licences, on-premise, team skills).
6. **Functional** — users and goals, main features and flows, business rules that matter, out of
   scope, first things to build or fix (from the tracker when connected). Existing modules we will
   build on: propose `/flow-retro <scope>` for each, do not document them all now.
7. **No stack yet** — after the functional brief, delegate to `flow-architect`: two or three stack
   options (components, fit, trade-offs, cost of change later) with a recommendation. I choose.
8. **Apply** what I validated:
   - stack: `python3 tools/stack.py apply --stack … [--dir …] [--cmd …] --prune`; a stack without a
     pack gets `.ai/stacks/<stack>.md` from `.ai/stacks/generic.md`, filled from the discovery;
   - design system (projects with screens): show `python3 tools/design.py list`, ask me which design
     skill to use (or to create one with `tools/design.py new design-<name>` from the design-system
     docs and package — no brand asset, no guessed token), then `python3 tools/design.py use …`;
     then which design sources to connect in `.ai/mcp.yaml` (`storybook`, `figma`, `shadcn`, `mobbin`),
     with your recommendation from what the discovery showed;
   - charter: the remaining `{{…}}` of `.ai/project.md`; guardrails: `.ai/architecture/guardrails.md`
     for THIS project (remove the example rows that do not apply);
   - rules of existing agent instructions (`docs/discovery/existing-*`, `.cursorrules`…) that still
     hold: into `.ai/project.md` "Out of scope", the guardrails or the stack pack — tell me which;
   - ADRs: `flow-architect` drafts one per expensive-to-reverse choice (stack, architecture style,
     persistence, auth, hosting), status `proposed`, numbered after `0001`. I accept them, you never do;
   - references: existing code → `.ai/references/README.md` (real paths, via `flow-explorer`);
     greenfield → `docs/plans/<today>-walking-skeleton/` with `plan.md` from
     `.ai/workflow/templates/plan-skeleton.md` and `metrics.yaml`, adapted by `flow-planner` to the
     stack and the first use case; then `python3 tools/gate.py <plan> --stage plan`.
9. **Close the setup** — `python3 tools/doctor.py`; show me what is left (`warn`/`FAIL`), the decisions
   taken (the "Decisions" section of the discovery), the ADRs to accept, the candidate first work items,
   and the next command: `python3 tools/gate.py approve <plan> plan` then `/flow-run` (greenfield), or
   `/flow-spec <first item>`. Stop there.

Commit the setup on a branch `chore/flow-start` only when I say so; never push.
