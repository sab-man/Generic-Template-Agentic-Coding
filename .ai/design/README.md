# `.ai/design/` — catalogue of design-system skills

One folder per design system, in the Agent Skills format (`SKILL.md` + `references/`). A skill here
is **not** active by default: the project chooses its own in `.ai/design.yaml`, and the generator
installs only those, for the roles listed there (by default `flow-planner`, `flow-ui`, `flow-reviewer`).

| Command | Effect |
|---|---|
| `python3 tools/design.py list` | the catalogue, with the skills in use marked |
| `python3 tools/design.py use design-<name> [...]` | selects them (replaces the list) and regenerates; `use` without a name clears it |
| `python3 tools/design.py new design-<name>` | copies `design-example` to a new skill to fill |
| `python3 tools/init.py … --design design-<name>` | selects at project creation |

## Writing a design skill

- Name: `design-<name>`, the same in the folder and in the `name:` of `SKILL.md`.
- `description`: say when to load it (any screen, component or style work in this project).
- Keep `SKILL.md` a short procedure; put details in `references/` (installation, component lookup,
  tokens, typography, theming, visual rules), read only when the step needs them.
- Point at the **sources of truth inside the installed package** (component catalogue, type
  definitions, token stylesheet): agents must check a component, prop or token there, never recall it.
- No brand assets, secrets or private URLs in the skill. A skill shared by several repositories is
  better installed as a shared context (`tools/init.py --context`), then copied or linked here.

`design-example` is a neutral model with placeholders (`@your-org/design-system-react`, prefix `Ds`,
tokens `--ds-*`). Selecting it as is makes agents stop and ask for the real values.
