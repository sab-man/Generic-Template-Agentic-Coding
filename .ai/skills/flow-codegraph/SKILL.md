---
name: flow-codegraph
description: Use the graphify knowledge graphs (MCP graphify for this repo, graphify-reference for the reference implementation) to answer structure questions cheaply — callers, dependencies, communities, paths between concepts — before reading files. Use for exploration, planning, impact analysis and architecture review.
---

# Code knowledge graph (graphify)

Graphs are built locally from the AST (tree-sitter, no LLM, no network) into `graphify-out/`
(git-ignored) with `graphify update .`. `graphify hook install` rebuilds them after each commit and
checkout (code only). CLI equivalents of the MCP tools: `graphify query "<question>"`,
`graphify path "A" "B"`, `graphify affected "X"`, `graphify god-nodes`.

| Question | Tool |
|---|---|
| Where is concept X, what is around it? | `query_graph` ("X") then `get_node` |
| Who calls / uses X? What does X depend on? | `get_neighbors` |
| How does A reach B? (call chain, layer crossing) | `shortest_path` |
| What are the modules / clusters? | `get_community`, `graph_stats` |
| What are the central, risky nodes? | `god_nodes` |
| What does a change to X impact? | CLI `graphify affected "X"` |

## How to use it in work

- **Planning:** list the god nodes and communities the change touches; a change near a god node gets
  extra tests in the plan.
- **Dependency-direction check:** `shortest_path` from the changed component to the callee; a path
  that breaks the layering in `guardrails.md` is a finding.
- **Reference imitation:** `graphify-reference` → find the screen/hook/endpoint closest to the
  task, then open those files.
- The graph can be stale: confirm every claim in the source before writing it in a plan or a review.
- Use `graphify update`, never `graphify extract` or `/graphify` in an assistant: their semantic pass
  sends docs, PDFs and images to a model provider. Code only.
- `graphify affected "X"` lists what a change to X impacts — use it for the plan's risk section.
