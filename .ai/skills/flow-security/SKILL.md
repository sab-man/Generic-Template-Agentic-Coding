---
name: flow-security
description: Security and data rules for agents — authorization, authentication, secrets, personal data and data sovereignty for AI tools. Use for any change touching auth, permissions, user data, logs, fixtures, configuration or third parties.
---

# Security and data

- **Authorization** is checked server-side on every endpoint; the UI only hides. Never bypass a
  permission check, and name the permission a new endpoint requires.
- **Authentication** is done at the project's entry point (gateway, middleware); a service never
  trusts a call that bypassed it. A SPA holds no secret: `VITE_*`-style variables are public.
- **Secrets** come from the environment or the project's secret manager. Never in code, fixtures,
  plans, evidence or logs. `.env*` files with real values are never committed.
- **Third parties** are reached through one dedicated boundary (client or connector), not from
  business modules.
- **Personal data**: minimal in responses, never in logs; exports need the spec to say so.
- **Input handling** (OWASP Top 10): parameterised queries, never string-built SQL or shell
  commands; output encoded for its context (no XSS); CSRF protection on cookie-authenticated
  writes; file paths and URLs from input normalised and checked (no path traversal, no SSRF to
  internal addresses); no unsafe deserialisation; errors returned without stack traces or internals.
- **Check, don't recall**: for auth, crypto and input validation, follow the framework's current
  security guide (`context7` or official docs for the installed version), not memory.
- **Data sovereignty for AI tools**: agents see code and synthetic data only. No production data,
  dumps, real names, identifiers or documents in prompts, fixtures, screenshots or plans — model
  providers are third parties.
