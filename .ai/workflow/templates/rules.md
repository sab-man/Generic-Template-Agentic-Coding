# Rules — <scope>

> Durable business rules of `<scope>`: the behaviour we want, maintained after delivery.
> One rule = one `### R-<SCOPE>-<nnn> — <title>` heading. IDs are never reused.
> `verify: test` (default): at least one test cites the ID (name, tag or comment) — CI checks it
> (`python3 tools/ci.py rules`). `verify: human`: checked in review only.
> `status: planned`: agreed for a later plan, no test required yet — the plan that delivers it removes the line.
> Changed through a plan's "Durable rules" section, in the same PR as the code; code owners review.

### R-<SCOPE>-001 — <rule in one line>

- verify: test
- since: <YYYY-MM-DD> · <plan folder>

<Precise statement: who, what, when, and what is refused. Give examples of edge cases.>
