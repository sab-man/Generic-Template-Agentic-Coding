---
description: Prepare the human review — gate status, PR description, what to look at first
agent: flow-lead
argument-hint: '[plan]'
---
Prepare my review of the plan `$ARGUMENTS` (default: `docs/plans/.active`).

1. Run `python3 tools/gate.py <plan> --stage final`, `python3 tools/ci.py rules` and
   `python3 tools/ci.py guard --base <base of the plan>`; show the results.
2. Write a PR description: link to the plan folder, track, what changed per task, durable rules
   added/changed/removed, the review verdicts, the evidence index (executed / failed / not verified),
   and the open points. Say that the proof of record is the CI run on the merge commit.
3. List the 5 places in the diff that deserve my attention first (risk first: permissions,
   persistence, contracts, shared elements, ADR-related changes, changes to tests), with `path:line`.
Do not push and do not open the PR unless I ask.
