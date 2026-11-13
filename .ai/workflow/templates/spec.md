---
status: draft          # draft | approved — set by `gate.py approve` (developer)
owner: <developer>
date: <YYYY-MM-DD>
---

# <Title>

## Intent

<One paragraph: who needs what, and why now.>

## Users and context

- **Users:** <roles, with their permissions if known>
- **Entry point:** <screen, route, event>
- **Existing behaviour to keep:** <links to code or docs>

## Business rules

1. <rule — precise, testable>

## Data

- **Read:** <entities, source component>
- **Written:** <entities, owning component>
- **Personal data:** <yes/no — which fields>

## Acceptance criteria

- [ ] AC1 — Given <state>, when <action>, then <observable result>.
- [ ] AC2 — <command> returns <expected output>.

## Durable rules

<!-- Rules of docs/specs/<scope>/rules.md this change adds, changes or removes, or "none".
     A rule states desired behaviour; observed behaviour from a retro-spec is not a rule until
     the developer accepts it here. -->
- R-<SCOPE>-<nnn> — added | changed | removed — <one line>

## Out of scope

- <what we explicitly do not do now>

## Open questions

- <question> — <recommended answer>
