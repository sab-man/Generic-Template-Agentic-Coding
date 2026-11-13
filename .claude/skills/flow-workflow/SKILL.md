---
name: flow-workflow
description: The agentic method — plan folders, tracks (short, normal, sensitive), lifecycle, waves and parallelism, gates G1–G8, final review, durable rules, continuation and resume. Use whenever you create, read, execute or review a plan under docs/plans/.
---

# workflow

- Method: `.ai/workflow/lifecycle.md`. Gates: `.ai/workflow/gates.md`. Templates: `.ai/workflow/templates/`.
- Active plan: `docs/plans/.active` (one line, the folder name).
- Check a plan: `python3 tools/gate.py docs/plans/<plan> --stage spec|plan|run|final|close`.

## Rules agents forget

1. Only the developer approves (`python3 tools/gate.py approve <plan> spec|plan`). Never run it,
   never write `status:` or `approved_*` lines. A material edit after approval needs a new approval.
2. The track follows the risk. When the work turns out riskier, say so and propose the new track.
3. A task is ticked only after the lead verified the diff, ran the check, and wrote the `- Done:` line.
4. A task writes only its `Files`. A local extra file: `- Extra files: \`path\` — reason`. A shared
   element not in its `Shared`: stop and report.
5. Out-of-scope findings go to `learnings.md`, never into the diff. Subagents put them under
   "Learnings" in their evidence; only the lead writes `learnings.md`.
6. A REJECT from `flow-qa` or `flow-reviewer` blocks; two rejects on the same point → ask the developer.
7. Never push, never merge, never edit what checks you (`tools/`, `.github/`, tests to make them pass).
8. Every task has a `category:` from `.ai/llm.yaml`; the lead delegates to the variant of that category.
9. Tests cite the durable rule they prove (`R-<SCOPE>-<nnn>` in the test name or a comment).
10. A stub is missing, not partial; a test that cannot fail is not evidence; code nothing calls is
    not delivered (`flow-test-integrity`). Commits follow `flow-commit`.
