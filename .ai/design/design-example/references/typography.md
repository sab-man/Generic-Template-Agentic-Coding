# Typography

Use the library's typography components instead of raw text elements:

| HTML | Component | Purpose |
|---|---|---|
| `<h1>`–`<h6>` | `DsHeading` | titles of pages and sections |
| `<p>`, `<span>` | `DsText` | body text, labels, inline text |
| hero text | `DsDisplay` | short, large text of landing sections |

```tsx
import { DsHeading, DsText } from '@your-org/design-system-react';

<DsHeading level={1}>Contracts</DsHeading>
<DsText>Body text</DsText>
```

Props (level, size, weight…): read `DsHeadingProps`, `DsTextProps`, `DsDisplayProps` in the types.

## Rules

- One visual hierarchy: few sizes and weights, used consistently.
- Line length about 50–75 characters for running text.
- Text and background tokens used as matching pairs, so contrast holds in every theme.
