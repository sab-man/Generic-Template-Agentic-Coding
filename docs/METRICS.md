# Measures — is the agentic method worth it here?

The template claims better traceability and quality for a bounded human effort. These measures let
a project check that claim with numbers, per work item and over a pilot, instead of opinions.

## What is measured

| Source | Who | What |
|---|---|---|
| `plan.md`, `evidence/`, `learnings.md`, git | derived by `tools/metrics.py` | track, tasks, categories, agents, parallel waves, extra files, evidence files, commits, approval date, lead time, resumes, handoffs, pauses |
| `metrics.yaml` — counters | `flow-lead`, as events happen | rejects (plan-critic, QA, review), retries, model fallbacks, amendments (re-approvals), human interventions |
| `metrics.yaml` — close | the developer, at `/flow-close` | minutes spent, corrections asked after review, cost (USD / tokens, if known), outcome |
| `fixes:` in a later plan | planner | escaped defect: a bug delivered by an earlier plan and fixed after merge |

`metrics.yaml` is created by `/flow-spec` from `.ai/workflow/templates/metrics.yaml`. G8 (close)
requires its `outcome`: `accepted`, `partially-accepted` or `abandoned`.

## Indicators

```bash
python3 tools/metrics.py                  # table per plan + indicators, overall and per track
python3 tools/metrics.py --since 2026-11-01 --csv > metrics.csv
python3 tools/metrics.py --json           # for a dashboard
```

| Indicator | Meaning | Signal |
|---|---|---|
| Accepted rate | closed items accepted as delivered | < 80 %: criteria or plans too vague, or tasks too big |
| First-pass review | items with no review REJECT | low: implementers miss the references or the guardrails |
| Rework per task | (rejects + retries) / tasks | rising: wrong category (model too weak) or missing references |
| Human minutes per accepted task | the real cost of supervision | compare with your estimate without agents |
| Cost per accepted task | tokens spent per useful result | compare model chains (`llm.yaml`) on similar items |
| Lead time | plan approval → last task commit | waiting on approvals or on blocked tasks |
| Escaped defects | fixes pointing back to a plan | quality that the gates did not catch |

## Collecting the cost

Token cost depends on the tool: the provider console or usage page (API keys, gateway dashboards),
the tool's own usage report when it has one, or the gateway logs filtered by date. Subscriptions
without per-token billing: leave `cost.usd` empty and record `tokens` if the tool shows them — the
human minutes stay the main cost indicator.

## Reading the pilot (3 to 5 items, then every quarter)

1. Per track: is `sensitive` worth its four review passes (rejects caught by F1–F4 vs. minutes)?
   Is `short` really short (minutes per task)?
2. Per category: which `llm.yaml` chain has the most rework? Move tasks up a category, or change the chain.
3. Per agent: where do interventions concentrate? That prompt or skill needs a rule (REX).
4. Decide, write it in the REX, and change the template where the numbers say so — not elsewhere.

The numbers are self-reported in part (counters, minutes): they show trends inside a team, not a
benchmark between teams.
