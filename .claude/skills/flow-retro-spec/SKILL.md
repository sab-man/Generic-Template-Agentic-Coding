---
name: flow-retro-spec
description: Reverse-engineer an existing feature or module into a short, verified spec (what it does, rules, endpoints, data, permissions, screens) with path:line evidence. Use before building on top of existing behaviour — e.g. a new app that reuses the screens and APIs of an existing one — or when a documented system has no documentation.
---

# Retro-spec — document what exists before building on it

Output: `docs/specs/<scope>/` — one `README.md` per scope (module, feature, API surface). It is
reference material for specs and plans, not a plan.

## Steps (confirm with the developer between steps 1 and 3)

1. **Scope** — list what you are about to document (repos, modules, screens, endpoints) and why the
   current work needs it. Wait for the developer's ok.
2. **Map** — with `flow-codegraph` and `rg`: entry points (routes, controllers, pages), services,
   data owned and read, events produced and consumed (verify the producers and the listeners / subscribers),
   permissions checked, external calls.
3. **Write** — per scope:
   - Purpose (2 lines) and users.
   - Behaviours as rules, each with `path:line`.
   - API surface: method, path, permission, request/response fields (with their naming convention), errors.
   - Screens: route, components, states, permissions, i18n namespace.
   - Data: tables/entities owned, read from elsewhere (and through what).
   - Known gaps and oddities (dead code, TODOs, inconsistencies) — facts, no fixes.
   - Candidate rules: behaviours that look intended, phrased as rules, for the developer to accept
     into `rules.md`. Observed is not desired: a historical bug must not become a requirement.
4. **Verify** — every claim has a `path:line`; anything inferred is marked *inferred*.

Keep it short: what a planner needs to build on it, not a full manual. Prefer linking to existing
docs of the source repository (README, `docs/`, API specs) over rewriting them.
