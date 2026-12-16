---
name: flow-mockup
description: Screen mockups as part of the spec — when to offer them, the format, the validation with the developer, what happens when a mockup contradicts a criterion. Use when a work item adds or reshapes screens or flows (UI/UX), when drafting spec.md or plan.md, and when building or checking a screen that has mockups.
---

# Mockups

A mockup is an **agreed picture of a screen before any code**. Once the developer validates it, it is
part of the spec: approved with it, protected by its hash, and checked at the end.

## When to offer

- The work item adds a screen or a flow, or reshapes one (layout, states, navigation). Not for a
  copy change, a token swap, a bug fix with no visible change.
- `flow-planner` asks **once**, during the criteria interview, with a recommendation: "This adds
  screens S1…S3. Do you want mockups first? I recommend yes / no because …".
- **No**: write `- Mockups: no` in the `## Mockups` section and go on as usual (design system, UI
  references, `flow-ui`). **Yes**: follow this skill; nothing is coded before the mockups are validated.

## Format

- One file per screen in `docs/plans/<plan>/mockups/`, named `s<n>-<slug>.html` (`s1-contract-list.html`).
  Static, self-contained HTML + CSS, no network, no script needed, **synthetic data only**.
- Low fidelity by default: structure, content hierarchy, labels, actions, states and navigation. Use
  the design system's names and tokens when the project has one, but exact spacing, colours and
  typography come from the design system at build time, not from the mockup.
- Every screen shows its states, as sections of the same file (`#state-nominal`, `#state-empty`,
  `#state-loading`, `#state-error`, `#state-forbidden`) — those the screen has, and says which it
  does not have and why.
- The developer prefers Figma or Penpot: keep the link in the section **and** commit an export
  (PNG, PDF or HTML) in `mockups/`. The hash only covers files in the repository.

## Validate with the developer

1. Build the screens (`flow-planner` writes them; `flow-ui` may be asked to help with the design system).
2. Show them: open each file with `playwright` and give the developer the screenshots, one per
   screen and state, or the path to open. One round = a few screens, with your recommendation.
3. Change what they ask. Repeat until they say each screen is good.
4. Record in `## Mockups`: `- Mockups: yes`, then one line per screen: `S1 <name> — states — `mockups/s1-….html``.
   Acceptance criteria cite the screens (`AC4 — S2 shows …`). Then the developer approves
   (`gate.py approve`): the criteria **and** the files under `mockups/` are covered by the hash.

## When a mockup contradicts the spec

Precedence: **the written criteria, business rules, durable rules and ADRs win over a mockup.**
But you never decide the conflict yourself.

1. Do not pick a side and do not quietly change the mockup or the criterion.
2. Write the conflict in the `## Mockups` section as `[CONFLICT: S2 shows a delete button, AC3
   forbids deleting a signed contract]`. While one is there the gate refuses the approval (G1).
3. Tell the developer, with the two options and your recommendation, and **wait**.
4. They decide. Apply exactly their decision (change the mockup, or the criterion, or both), remove
   the marker, and record the decision in `decisions.md`.

## After approval

- Nobody edits `mockups/`. A changed mockup invalidates the approval; the developer re-approves.
- `flow-ui` builds from the mockup: same screens, same states, same actions, same navigation, with
  design-system components. If a mockup cannot be built (missing component, contradiction found while
  coding), **stop and report to `flow-lead`**; do not improvise or edit the mockup.
- `flow-qa` captures each screen and state of the built UI and sets it next to the mockup; every
  difference is listed in the evidence as "intended (design system)" or "deviation".
- `flow-reviewer` (F1) checks that every screen and state of the mockups exists and is reachable, and
  lists the deviations.
