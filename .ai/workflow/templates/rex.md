# REX — <Title>

- **Plan:** `docs/plans/<plan>`
- **Tools and models used:** <models and tools per role, …>
- **Duration:** <spec approved → merge>

## What worked

- <practice, agent, skill, gate>

## What did not

- <where agents went wrong, where the dev had to step in, and the root cause>

## Numbers

Paste the output of `python3 tools/metrics.py docs/plans/<plan>` (from `metrics.yaml`, the plan and git)
and comment the numbers that surprised you.

| Metric | Value |
|---|---|
| Tasks / parallel waves | |
| Rejects (plan-critic / QA / review) · retries · fallbacks | |
| Human interventions · minutes · corrections after review | |
| Cost (USD / tokens) | |
| Lead time (approval → last commit) | |

## Template changes proposed

| Change | File in the template | Why |
|---|---|---|
| <e.g. add rule X to flow-ui> | `.ai/agents/flow-ui.md` | <the failure it prevents> |

## Durable learnings to promote

- <learning> → <project `.ai/` | stack pack | `.ai/references/` | shared context | template>
