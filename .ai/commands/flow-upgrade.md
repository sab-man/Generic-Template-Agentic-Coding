---
description: Bring the latest template changes into this project (patches, regeneration, review) — never commits
agent: flow-lead
argument-hint: <path of the template clone>
---
Upgrade this project from the template at: $ARGUMENTS

The developer's request for this command is the explicit request that `AGENTS.md` requires to change
`tools/`.

1. Check that the template path is a full, up to date clone (`git -C <template> status`, `git pull`
   is the developer's call — ask before pulling) and that this project's working tree is clean. If
   not clean, stop and ask.
2. Run `python3 <template>/tools/upgrade.py . --dry-run` and show the result: what would be applied,
   what is already applied, what does not fit.
3. After my ok, run `python3 <template>/tools/upgrade.py .`. It patches the files, then regenerates
   the tool files with `tools/agents_sync.py`. It never overwrites a file and never commits.
4. For every patch that did not fit, show the conflict and merge it by hand with me — the project's
   own change stays, the template's change is added around it.
5. Run the tool tests (`python3 -m unittest discover -s tools/tests`) and
   `python3 tools/agents_sync.py --check`. Show `git status` and the diff of `tools/`, `.ai/` and
   `AGENTS.md` and say what to look at first. Code owners review `tools/`.
6. Stop. I commit and push myself.
