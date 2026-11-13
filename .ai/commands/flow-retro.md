---
description: Reverse-engineer existing behaviour (a repo, module, screen or API) into a verified retro-spec before building on it
agent: flow-lead
argument-hint: <scope>
---
Document existing behaviour before we build on it: $ARGUMENTS

Delegate to `flow-planner` with the `flow-retro-spec` skill (and `flow-explorer` for the searches).
1. Propose the scope and stop for my ok.
2. Write `docs/specs/<scope>/README.md` with `path:line` evidence for every observed behaviour.
   List the behaviours that look like intended rules as *candidate rules*; they enter
   `docs/specs/<scope>/rules.md` only when I accept them — an observed bug is not a rule.
3. Ask `flow-plan-critic` to check that every claim is backed by code; fix what it rejects.
Report the files written and the gaps found.
