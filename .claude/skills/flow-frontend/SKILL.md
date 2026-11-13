---
name: flow-frontend
description: Front-end conventions for agents — reuse order, API access, i18n, permissions, forms, states, accessibility. Use for any screen, component or styling work.
---

# Front-end

Read the stack pack in `.ai/stacks/` first; it names the project's libraries. When the project
selects a design-system skill (`.ai/design.yaml`), follow it — it overrides the generic rules below. Then:

- **Reuse order:** design-system component → existing component of the project → new small component.
  Tokens for colour, spacing, typography; no hard-coded values that a token covers.
- **Server state:** one shared HTTP client and one data-fetching layer; no ad-hoc `fetch` in components.
- **States:** every screen has loading, empty, error and success states.
- **i18n:** no literal user-facing strings in components; keys in the project's locale files.
- **Permissions:** hide what the user cannot do, but the back-end still enforces.
- **Forms:** the project's form library, field-level errors, submit disabled while pending.
- **Accessibility:** labels, keyboard navigation, focus order, WCAG AA contrast.
- **Evidence:** a component test or a browser screenshot per task (see `flow-evidence`).
