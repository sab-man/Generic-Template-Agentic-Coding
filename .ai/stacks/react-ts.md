# Stack pack — react-ts (web front-ends)

Reference implementation: named in `.ai/project.md`. Skill: `flow-frontend`.

## Baseline (adapt to the project, record changes as ADRs)

| Concern | Choice |
|---|---|
| Build | Vite + React + TypeScript, alias `@/` → `src/` |
| Styling | Tailwind with the project's design-system preset or tokens |
| Server state | `@tanstack/react-query` + one shared axios (or fetch) instance |
| Routing | `react-router-dom` |
| Forms | `react-hook-form` + a schema validator (`zod` or `yup`) |
| i18n | `i18next` + `react-i18next`, one locale folder per language |
| Tests | Vitest + Testing Library; Playwright for browser QA scenarios |
| Quality | ESLint + Prettier, husky + lint-staged |

## Decisions a new project should make (and record as an ADR)

- **Test runner.** Vitest + Testing Library is the default; Playwright when the plan needs a browser.
- **Node.** Start on the current LTS unless the deployment image forbids it.
- **Dependencies.** Every dependency added is justified in the plan; avoid heavy editors and PDF
  libraries unless the spec needs them.

## Gotchas

- **Axios `blob` under Vitest/JSDOM**: the XHR adapter fails with `object.stream is not a function`;
  use the `fetch` adapter in the download test and restore the client afterwards.
- **Modal and i18n**: a modal whose namespace loads on mount suspends the app and a focus trap may
  remember `body` (focus not restored) — invisible in jsdom where i18n is synchronous. Use
  `useTranslation(ns, { useSuspense: false })` or preload the namespace.
- **Portals and events**: synthetic React events bubble through the React tree across `createPortal`;
  an Escape handler on a container also receives the Escape of a modal rendered from its children.
- **URL state**: `setSearchParams({ x })` replaces every other query parameter — merge them.
- **Contrast**: check every status colour against WCAG AA before using it with text.
- **i18n lint**: `eslint-plugin-i18next` in `jsx-text-only` mode does not see strings in `.ts` files;
  the `all` mode raises many false positives — decide a mode or an exclusion list per project.
- **Browser QA**: run Playwright against the real back-end in a mock profile; fonts served through a
  symlinked `node_modules` in a worktree may 403, so measure widths with the fallback font in mind.

## Size — signal, not blocker

Heuristics (not an industry norm): file ~300 lines, alert at 500, function or component ≤ 50
lines. Use ESLint, set to warning:
`"max-lines": ["warn", { "max": 500, "skipBlankLines": true, "skipComments": true }]` and
`"max-lines-per-function": ["warn", { "max": 50, "skipBlankLines": true, "skipComments": true }]`,
off for generated files, locales and test fixtures. A page component is often longer than
50 lines because of JSX: extract sub-components when it mixes responsibilities, not to meet the
number. Other exceptions in `.ai/project.md` "Size exceptions" with a reason. CI
(`tools/ci.py guard`) warns on touched files above 500 lines.

## Commands (fill `.ai/project.md`)

`npm ci` · `npm run dev` · `npm run lint` · `npx tsc --noEmit` · `npx vitest run` · `npm run build`
