# Visual and UX rules

> Replace the **example values** below with the rules of your design system; delete what does not
> apply. Agents follow this file for library components and custom ones alike.

## UX principles

- Clarity first: plain words, the information the user needs to act, nothing more.
- Only useful, actionable features on a screen; hide internal steps from the user.
- As few actions as possible for the main journey; obvious next step at each state.

## Foundations

- **Accessibility** — WCAG 2.1 AA: perceivable (text alternatives, captions), operable (keyboard,
  enough time), understandable (clear language, predictable navigation, error prevention), robust
  (standard elements, correct ARIA). Contrast is not the whole of it: name controls for screen readers
  by their meaning in context ("Close", "Cancel").
- **Colour** — tokens by purpose (background, border, text, icon); a custom colour meets AA contrast.
- **Icons** — the icon set the design system names, through its icon component; never the only
  carrier of a meaning or an action (add a label or an accessible name).
- **Spacing** — spacing tokens only, on one grid; similar elements get the same spacing.

## House style — example values, replace them

- Corners: `<e.g. no radius: --ds-semantic-size-border-radius-none>`.
- Separation: `<e.g. borders and backgrounds; shadows only on floating elements (menus, dialogs)>`.
- Brand elements: `<e.g. the brand separator component, used sparingly>` — brand assets come from
  the design system package or its official asset location, never copied into the repository.

## Do not restyle library components

Add layout around them (margin, grid placement, position); never override their colours, padding,
borders or fonts. A needed variant is a request to the design-system owners, noted in the evidence.
