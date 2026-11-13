# Specs that outlive the plans

One folder per scope (module, feature, API surface): `docs/specs/<scope>/`.

| File | Written by | Content |
|---|---|---|
| `README.md` | `/flow-retro` | **observed** behaviour, with `path:line` — reference material, not requirements |
| `rules.md` | plans (template `.ai/workflow/templates/rules.md`) | **desired** behaviour: rules `R-<SCOPE>-<nnn>`, each cited by tests |

A plan's spec says which rules it adds, changes or removes; the change to `rules.md` lands in the
same PR as the code and is reviewed by the code owners. CI (`tools/ci.py rules`) fails when a
`verify: test` rule has no test citing it, or a test cites a rule that does not exist.
What CI cannot check: that the test really proves the rule — that is the reviewer's F1 job.
