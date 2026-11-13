---
description: Write the execution plan (and have it critiqued when the track calls for it)
agent: flow-lead
argument-hint: '[plan]'
---
Plan the work item `$ARGUMENTS` (folder under `docs/plans/`; if empty, use `docs/plans/.active` or the latest folder).

1. Sensitive track: check gate G1 (`python3 tools/gate.py <plan> --stage spec`); if it fails,
   stop and tell me why.
2. Delegate to `flow-planner` to write `plan.md` from `.ai/workflow/templates/plan.md`: track, criteria
   (short/normal), durable rules, ADR impact and call graph, tasks with `Files`, `Shared` and `Uses`
   found with the code graph, waves that are independent by contract.
3. Run `python3 tools/gate.py <plan> --stage plan` and fix what does not depend on my approval
   (categories, wave clashes, missing sections).
4. Sensitive track, or a doubt from the planner or from me: delegate to `flow-plan-critic` and write
   its verdict to `reviews/plan-critic.md`. If REJECT, have `flow-planner` fix the findings and repeat
   (at most twice, then ask me).
5. Show me the TL;DR, the track and why, the ADR impact, the parallel waves and the questions, and
   stop. I approve with `python3 tools/gate.py approve <plan> plan`.
