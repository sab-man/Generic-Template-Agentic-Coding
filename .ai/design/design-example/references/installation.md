# Installation

## Prerequisites

- The framework version the package requires (`<React ≥ version>`), an initialised front-end project.
- The project's package manager (lockfile present: `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `bun.lock`).

## Install

```bash
<package manager> add @your-org/design-system-react
```

Pin the range the design system recommends (e.g. `~` if it ships breaking changes in minor
versions). The lockfile change goes in the same commit as the manifest (`flow-commit`).

## Import the stylesheet

Once, in the entry point, **before** the project's own styles:

```ts
import '@your-org/design-system-react/css';
```

## Fonts

If the stylesheet loads fonts remotely (`@import` at its top), check the framework keeps it; some
bundlers drop remote imports, then load the fonts explicitly, **before** the design-system stylesheet.
Do not assume font files are bundled in the package.

## Verify

- `node_modules/@your-org/design-system-react/` exists at the version of the lockfile.
- The stylesheet import is present once; fonts load once (check in the browser network panel).
