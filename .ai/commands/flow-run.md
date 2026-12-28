---
description: Execute the approved plan wave by wave, with evidence, then the final review
agent: flow-lead
argument-hint: '[plan]'
---
Execute the plan `$ARGUMENTS` (folder under `docs/plans/`; if empty, use `docs/plans/.active`).

Follow `.ai/agents/flow-lead.md` exactly.

1. Check gates G1–G3: `python3 tools/gate.py <plan> --stage plan`. If they fail, stop and tell
   me what needs my approval.
2. Write the plan folder name into `docs/plans/.active`. If tasks are already ticked or the working
   tree is not clean, follow "Resume" of the lead first. Then `python3 tools/clean.py --apply`: it removes the
   finished worktrees of earlier sessions and keeps those that still hold work.
3. For each wave, in order: delegate each open task to its agent (in parallel only with worktree
   isolation, otherwise one after the other), verify the diff and the verification command yourself,
   check the evidence file, commit, then tick `[x]` with the `- Done: <commit> · <evidence>` line.
   After a wave of two tasks or more, run build and tests on the recomposed state and write
   `evidence/W<n>-integration.md`.
4. After the last wave, run `flow-qa` on the whole plan, then the final review: one `flow-reviewer`
   pass on the four axes → `reviews/final.md` (short, normal), or four passes F1–F4 →
   `reviews/F<n>.md` (sensitive). Fix and re-review any REJECT.
5. Check `python3 tools/gate.py <plan> --stage final`, then `python3 tools/clean.py --apply`. Report the result,
   with any worktree kept and why, and stop: I review the PR.

Do not stop while a task is open, unless a stop condition of `flow-lead` applies.
