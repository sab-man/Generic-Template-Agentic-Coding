# Architecture guardrails for agents

> Fill this file when the project starts, then keep it short. It is the operational digest that
> agents check code against (planner: "ADR impact", reviewer: F3). The reasons live in `docs/adr/`;
> this file says what to check. Delete the example rows you do not need.

## Layers and dependency direction

<!-- Describe the layers or modules of the system and which way dependencies may point. Example: -->

| Layer | Name | Examples |
|---|---|---|
| 1 | Interface | web front-end, public API, CLI |
| 2 | Application | use cases, orchestration |
| 3 | Domain | entities, business rules |
| 4 | Infrastructure | persistence, messaging, third-party clients |

Rule: dependencies point **inward** (1 → 2 → 3); infrastructure implements interfaces owned by the
domain. Any upward call, or a domain class importing infrastructure, is a finding.

## Decisions → what they mean in code

| ADR | Decision | Check in every plan and review |
|---|---|---|
| (example) 0003 | Each service owns its database | No cross-service table access; migrations live with the owner. |
| (example) 0004 | Events are versioned contracts | A new or changed event is a contract change in the same delivery. |

## Rules that are not ADRs but are enforced

- **Security** — authorization is checked server-side on every endpoint; the UI only hides.
- **Data** — agents work on code and synthetic data only. Never paste production data, dumps or real
  identities into a prompt, a fixture or a plan.
- **Contracts** — public API changes are backward compatible unless the spec says otherwise.

## When a change conflicts with an ADR

1. Stop. Do not implement around it.
2. `flow-architect` writes the conflict in the plan's `decisions.md`: the ADR, the conflict, options.
3. Either the plan changes, or a new ADR (status `proposed`) is drafted in `docs/adr/`.
4. Implementation resumes only once the developer has decided.
