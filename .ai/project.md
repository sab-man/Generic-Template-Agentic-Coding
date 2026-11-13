# Project charter

> Filled by `tools/init.py`, then completed by the developer. Agents read it on every task.
> Keep it short and factual; it is context, not documentation.

## Identity

- **Name:** {{PROJECT_NAME}}
- **Purpose (one sentence):** {{PURPOSE}}
- **Users:** {{USERS}}
- **Owner (validates specs and merges):** {{OWNER}}
- **Forge (CI, code owners, branch protection):** {{FORGE}}  <!-- github | gitlab -->

## Data

- **Isolation the product guarantees:** {{ISOLATION}}  <!-- none | per user | per tenant (client, organisation) — the sensitive track tests it server-side -->
- **Personal or regulated data:** {{PERSONAL_DATA}}  <!-- none | which, and the rules that apply -->

## Place in the architecture

- **Layer(s) / modules:** {{LAYERS}}  <!-- see .ai/architecture/guardrails.md -->
- **Calls (respect the dependency direction):** {{CALLS}}
- **Called by:** {{CALLED_BY}}
- **ADRs that apply most:** {{ADRS}}

## Stack

- **Stack pack(s):** {{STACKS}}  <!-- decided by /flow-start (tools/stack.py detect, then the developer); an ADR records it -->
- **Layout:** {{LAYOUT}}
- **Reference implementation to imitate:** {{REFERENCE_REPO}}  <!-- a sibling repository, or "none yet" (greenfield) -->
- **Design system:** {{DESIGN_SYSTEM}}  <!-- package and docs, or "none"; its agent skill is selected in `.ai/design.yaml` (catalogue `.ai/design/`, `tools/design.py`) -->
- **References inside this repository:** `.ai/references/README.md`  <!-- the files agents imitate, filled by the walking skeleton -->

## Commands

| Purpose | Command |
|---|---|
| install | {{CMD_INSTALL}} |
| run locally | {{CMD_RUN}} |
| lint | {{CMD_LINT}} |
| type-check / compile | {{CMD_TYPECHECK}} |
| unit tests | {{CMD_TEST}} |
| build | {{CMD_BUILD}} |
| e2e (browser QA) | {{CMD_E2E}} |

## Size exceptions

<!-- Files allowed above the size alert (500 lines), each with a reason. Example:
- `src/legacy/ContractMapper.java` — legacy mapper, split planned in plan 2026-11-…  -->

## Out of scope for agents

- {{OUT_OF_SCOPE}}
