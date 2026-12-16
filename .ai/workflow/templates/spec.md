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

## Mockups

<!-- UI/UX work only (skill `flow-mockup`). Default `no`. When the developer wants screen mockups:
     `- Mockups: yes` and one line per screen, e.g.
     `- S1 Contract list — nominal, empty, error, forbidden — `mockups/s1-contract-list.html``.
     Files live in `mockups/` next to this spec and are covered by the approval hash.
     A mockup that contradicts a criterion is written `[CONFLICT: …]` and waits for the developer. -->
- Mockups: no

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
