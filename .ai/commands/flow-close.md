---
description: Close a merged work item — durable rules, learnings, REX when it is worth it
agent: flow-lead
argument-hint: '[plan]'
---
Close the work item `$ARGUMENTS` (default: `docs/plans/.active`).

1. Check that the durable rules listed in the plan match `docs/specs/**/rules.md` and that
   `python3 tools/ci.py rules` passes.
2. REX: required for the sensitive track; otherwise only if there was an incident, a repeated
   difficulty or a reusable lesson — ask me. When written, `rex.md` from `.ai/workflow/templates/rex.md`,
   from the plan, the reviews, the learnings and the git history; ask me for what only I know (time
   spent, where I had to step in).
3. Sort each learning: project `.ai/` file, stack pack, `.ai/references/`, shared context, or the agentic template.
   Apply the project-local ones now; for the others, write the proposed change in the
   "Template changes proposed" table — do not edit shared repositories.
4. Measures: check the counters of `metrics.yaml` against the reviews and `learnings.md`, then ask me
   — in one question — for `human.minutes`, `human.corrections_after_review`, `cost` (if known) and
   `outcome` (accepted | partially-accepted | abandoned). Show `python3 tools/metrics.py <plan>`; if
   this work fixes a defect of an earlier plan, make sure `plan.md` says `fixes: <that plan>`.
5. Set `status: done` in `plan.md`, empty `docs/plans/.active`, and run
   `python3 tools/gate.py <plan> --stage close`.
6. Disk: `python3 tools/clean.py --apply` (finished worktrees). If this project builds Docker images, show me
   `python3 tools/clean.py --docker --images <repository>` and add `--apply` only when I agree.
