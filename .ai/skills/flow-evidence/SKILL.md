---
name: flow-evidence
description: What counts as evidence in plans and how to write evidence files (evidence/T<n>-*.md, QA files). Use after every task and every QA pass.
---

# Evidence

Template: `.ai/workflow/templates/evidence.md`. One file per task: `evidence/T<n>-<slug>.md`.

Counts as evidence:
- the real output of the verification command (trimmed, not paraphrased);
- a test name and its result;
- a screenshot path per UI state checked;
- an HTTP request/response pair (no tokens, no personal data).

Does not count: "should work", "tested locally", a summary of what the code does, output from a
command you did not run in this session.

Always fill "Revision tested" (the commit the commands ran on), "Failed or flaky" and "Not verified":
what you could not run and why. An honest gap is acceptable; a hidden one fails F1.

Evidence is a pointer, not a proof of record: the proof of record is CI on the merge commit. Do not
commit full logs or every screenshot — the excerpt that proves the point, and a link to the CI run.
Evidence of an older revision does not cover a later change to the same files: re-run.

After a wave of two tasks or more, the lead writes `evidence/W<n>-integration.md`: build and tests
on the recomposed state, with their real output.
