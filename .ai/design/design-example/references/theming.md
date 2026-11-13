# Theming

Only when the spec asks for it — many products intentionally ship one theme.

## How it works (typical)

The stylesheet defines the tokens per theme, switched by an attribute:

```css
:root, [data-theme] { /* light values */ }
[data-theme="dark"] { /* dark values */ }
```

Semantic tokens switch automatically: code that uses them gets the other theme for free.

## Activate

```html
<body data-theme="dark">   <!-- or "system" to follow the OS, if the design system supports it -->
```

```js
document.body.dataset.theme = 'dark';
```

## Rules

- Only semantic (or core) colour tokens; any hard-coded colour breaks a theme.
- Background and text tokens from the same pair; border and icon tokens of their own purpose.
- Evidence: one screenshot per theme for each state checked.
