---
status: accepted
date: <YYYY-MM-DD>
deciders: <developer>
platform-adrs: []
---

# 0001 — This project is developed agent-first with the agentic template

## Context

AI tools are used ad hoc by developers (OpenCode, Claude Code, Codex, Copilot), each with its own
prompts and model choice, and no shared method. Work done with an orchestrated method (spec, plan,
waves, evidence, final review) produced traceable and reviewable results; ad-hoc prompting did not.

## Options considered

1. **Ad-hoc assistance per developer** — fast to start, no traceability, quality depends on the person.
2. **A third-party orchestration plugin as is** — strong method, but tied to one tool and its release cycle.
3. **Our own agents and method, generated for every tool from `.ai/`** — one method, any tool,
   models enforced per role, versioned with the code.

## Decision

Option 3. The developer writes the spec and validates; agents plan, implement, test and review
following `.ai/workflow/`. Models are chosen in `.ai/llm.yaml` only, as profiles that can be switched per tool.

## Consequences

- Easier: review (plan + evidence + F1–F4 in the PR), onboarding, model governance, REX.
- Harder: small changes carry a minimum of ceremony (short path); the template must be maintained.
- Follow-ups: REX after the first project; promote learnings to the template.

## Confirmation

CI runs `tools/agents_sync.py --check` and `tools/gate.py` on every plan a PR touches.
