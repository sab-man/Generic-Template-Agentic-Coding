---
name: flow-commit
description: How agents commit — one coherent unit per commit, files staged explicitly, staged diff checked, conventional messages, no secrets, never on failing checks. Use whenever you commit, in a plan (one commit per task) or outside one (group pending changes by meaning).
---

# Committing

## Rules, always

- Stage files **by name**. Never `git add .`, `git add -A` or `git commit -a`; never `git add -p`
  without the developer (hunk splitting is a judgement call).
- Check what is staged before committing: `git diff --cached --stat`, then the diff itself. Only the
  intended files, no stray screenshot, log, temp file or generated output.
- Never commit a secret: `.env*` with values, keys, tokens, dumps, real personal data. If one is in
  the working tree, leave it out and warn.
- Never commit with failing build, lint or tests in the changed area, on top of merge conflicts, or
  with `--no-verify`. Never amend, rebase, force or push: the developer does.
- A lockfile goes with the manifest change that produced it; a generated file with its source.
- Message: `<type>(<scope>): <imperative summary>`, lower case, no final period, ≤ 72 characters.
  Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`, `build`, `ci`, `style`.
  In a plan, end with the task: `feat(contracts): add list endpoint (T3)`.

## In a plan

One commit per task, containing the task's `Files` (and `Extra files`), its tests, its evidence and
the documentation it updates. Re-run the task's verification **after** the commit; the hash goes on
the `- Done:` line.

## Outside a plan — grouping pending changes

1. `git status`, `git diff --stat`, then read each diff: list every discrete change.
2. Group by meaning, in this order: one feature slice (code + its tests + its docs) · one bug fix ·
   one refactor (with all updated imports) · config/tooling/dependencies · standalone docs ·
   formatting only. Never mix a fix with a feature, or a refactor with a behaviour change.
3. Each group must stand alone: it builds, its tests pass, no file appears in two groups. A group
   that would break the build alone merges with the group it depends on.
4. One file holding two concerns: ask the developer (commit it with the dominant group, or split hunks).
5. Commit groups in dependency order, then show `git log --oneline -<n>` to the developer.
