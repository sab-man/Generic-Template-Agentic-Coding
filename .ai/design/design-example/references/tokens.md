# Design tokens

## Source of truth

CSS custom properties at the top of the package stylesheet:
`node_modules/@your-org/design-system-react/<path>.css`. Search there before using a token; never
guess a name.

## Priority

1. Semantic tokens `--ds-semantic-*` — they carry the meaning and follow the theme.
2. Core tokens `--ds-core-*` — only when no semantic token fits.

## Patterns

```css
/* colours, by purpose */
color: var(--ds-semantic-color-text-*);
background-color: var(--ds-semantic-color-background-*);
border-color: var(--ds-semantic-color-border-*);
fill: var(--ds-semantic-color-icon-*);

/* sizes */
margin: var(--ds-semantic-size-spacing-*);
gap: var(--ds-semantic-size-spacing-*);
border-radius: var(--ds-semantic-size-border-radius-*);

/* typography — prefer the typography components */
font-family: var(--ds-semantic-font-family-*);
font-size: var(--ds-semantic-font-size-*);

/* elevation */
z-index: var(--ds-semantic-elevation-z-index-*);
box-shadow: var(--ds-semantic-elevation-shadow-*);
```

## Rules

- ✅ `color: var(--ds-semantic-color-text-neutral-primary);`
- ❌ `color: #333;` — a hard-coded value a token covers is a review finding.
- ❌ A token name not found in the stylesheet.
