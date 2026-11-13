---
description: Start a work item — choose the track, create the plan folder, write the criteria with the developer
agent: flow-lead
argument-hint: <work item>
---
Start a new work item for: $ARGUMENTS

1. Propose the track — `short`, `normal` or `sensitive` (`.ai/workflow/lifecycle.md#tracks`) — with
   a one-line reason based on impact and uncertainty, not size. Wait for my ok.
2. Create `docs/plans/<today YYYY-MM-DD>-<kebab-slug>/` with only what the track needs:
   - sensitive: `spec.md` from `.ai/workflow/templates/spec.md`;
   - short / normal: `plan.md` from `.ai/workflow/templates/plan.md` — criteria go in its
     "Acceptance criteria" section, the rest of the plan comes with `/flow-plan`;
   - always: `metrics.yaml` from `.ai/workflow/templates/metrics.yaml` (`docs/METRICS.md`).
   If `.ai/project.md` still has `{{…}}` placeholders, stop and propose `/flow-start` first.
3. Delegate to `flow-planner` to write the criteria: explore what exists (via `flow-explorer`), list
   the durable rules of `docs/specs/` that apply, then interview me — at most 5 questions per round,
   each with a recommended answer.
4. Leave `status: draft`. Show me the result and stop. For a sensitive spec I approve with
   `python3 tools/gate.py approve <plan> spec`.
