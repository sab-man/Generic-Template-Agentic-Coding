---
name: design-example
description: Model of a design-system skill — how to build React/HTML/CSS screens with the project's component library, design tokens, typography components, theming and visual rules. Copy it (`tools/design.py new design-<name>`) and replace the placeholders. When selected, use it for any screen, component or styling work, even when the request does not name the design system.
---

# Design system — `<Design System Name>`

> **Model with placeholders.** If this file still contains `@your-org/design-system-react`, `Ds…`
> or `--ds-…`, the design system is not configured: stop and ask the developer for the real package,
> component prefix and token prefix. Never guess them.

The project's component library is `@your-org/design-system-react` (React ≥ `<version>`). Its
components carry the prefix `Ds` (`DsButton`, `DsFormItem`); its tokens are CSS custom properties
`--ds-semantic-*` (preferred) and `--ds-core-*`.

## Procedure — in order, for every UI task

- [ ] 1. **Installed?** The package is in the project's dependencies and its stylesheet is imported
  once. Otherwise: [installation](./references/installation.md) — as a task of the plan, not on the fly.
- [ ] 2. **Find the component** before writing one: [component lookup](./references/component-lookup.md).
- [ ] 3. **Visual and UX rules** of the design system: [guidelines](./references/guidelines.md) —
  they apply to library components and custom ones alike.
- [ ] 4. **Tokens** for any custom CSS: [tokens](./references/tokens.md).
- [ ] 5. **Typography components** instead of raw text elements: [typography](./references/typography.md).
- [ ] 6. **Theming** (dark mode…) only if the spec asks for it: [theming](./references/theming.md).
- [ ] 7. **Custom component** only when the library has none: semantic HTML + TypeScript, styled with
  tokens, composed of library components where possible; note it under "Learnings" in the evidence
  as a candidate for the design system.
- [ ] 8. **Validate** (below) and put the result in the task evidence.

## Validate

1. Every imported component exists in the package (search its type definitions).
2. Every prop used is declared in the types; required props are set.
3. No hard-coded colour, spacing, radius, shadow or font — only tokens; every token name exists in
   the package stylesheet.
4. No raw `<h1>`–`<h6>` / `<p>` where a typography component exists.
5. Library component internals are not restyled — only layout around them (margin, grid, position).

## Critical rules

- Prefer the library over custom code; never invent a component, a prop or a token.
- Verify in the installed package (catalogue, types, stylesheet), not from memory or another version.
- Accessibility is part of the design system: WCAG 2.1 AA, keyboard, labels, focus, contrast.
