# Component lookup

## Naming

Components are PascalCase with the prefix `Ds`: `DsButton`, `DsFormItem`, `DsNavigationAction`.

## Find the right component

1. **Catalogue**: `node_modules/@your-org/design-system-react/<COMPONENTS.md or docs path>` — use
   its lookup table (by use case, name, category) and its list of common naming mistakes.
2. **Storybook** of the design system, through MCP `storybook` when it is enabled.
   A frame from the designer (MCP `figma`): map each of its layers to a library component first.
3. No match: build a custom component (step 7 of the parent `SKILL.md`).

## Before using a component

- Read its type definitions: `node_modules/@your-org/design-system-react/<types path>.d.ts`; search
  the component name, then its `…Props` type.
- Never invent a prop; set the required ones; copy the usage examples of the types or the stories.
- Import from the package entry point:

```tsx
import { DsButton } from '@your-org/design-system-react';
```

## Composition patterns (if the library offers them)

`asChild` replaces the root element while keeping the component's styles:

```tsx
<DsButton asChild>
  <a href="/home">Home</a>
</DsButton>
```
