# Démarrer un projet — neuf ou existant, toute stack

> Traduction de [`NEW-PROJECT.md`](NEW-PROJECT.md). En cas d'écart, la version anglaise fait foi.

Le template est agnostique : il n'impose jamais de stack. Il **découvre** ce qui existe (dépôt, git,
autres dossiers, tracker, docs), **montre** chaque constat avec sa source, **demande** de valider et
de combler les manques — la stack d'abord, puis le périmètre fonctionnel — et, s'il n'y a pas encore
de stack, **propose** deux ou trois options au choix.

## 0. Prérequis (une fois par machine)

```bash
pip install pyyaml                       # les outils
uv tool install "graphifyy[mcp]"         # optionnel : graphe de code local (ou pipx)
# au moins un outil agentique : Claude Code, OpenCode, Codex ou Copilot
```

Quel outil ? N'importe lequel. Dans `.ai/llm.yaml`, `use` indique les providers autorisés par outil :
Claude Code n'utilise que des modèles Claude (`claude_code: [anthropic]`, connexion avec ton compte
Claude), OpenCode utilise `opencode-go` par défaut. `doctor.py` affiche OpenCode comme « default
agentic tool » : c'est une étiquette, pas une obligation — travailler uniquement avec Claude Code ne
demande aucun changement. Pour mettre Claude en premier aussi dans OpenCode : `opencode: [anthropic,
opencode-go]` puis `python3 tools/agents_sync.py`.

## 1. Installer le template

Lancer `init.py` **depuis le dossier du template** (le clone du template, pas le nouveau projet) :
il copie le template vers la destination, qu'il crée.

| Situation | Commande |
|---|---|
| Projet neuf | `python3 tools/init.py ../mon-app --name "Mon App" --purpose "<une phrase>" --owner "<qui approuve>" --owners @org/leads` |
| Dépôt existant | `cd <repo> && git switch -c chore/agentic-template` puis, depuis le template : `python3 tools/init.py <repo> --adopt` |

Options communes : `--forge github|gitlab`, `--isolation none|per-user|per-tenant`, `--reference
<repo voisin à imiter>`, `--context NOM=GIT_URL` (règles partagées de l'organisation), `--design
design-<nom>` (skill de design system, `.ai/design/`). `--stack …` seulement si tu la connais déjà
et veux sauter la question : sinon `/flow-start` la détecte.

`--adopt` ne perd aucun fichier du dépôt : les fichiers manquants du template sont ajoutés,
`.gitignore` et `CODEOWNERS` sont complétés, un `AGENTS.md` / `CLAUDE.md` / instructions Copilot /
réglages MCP et outils existants sont déplacés dans `docs/discovery/existing-*` (leurs règles sont
fusionnées pendant `/flow-start`), tout autre fichier existant est conservé et listé. Rien n'est
commité. Si le dépôt a déjà des ADR dans `docs/adr/`, renuméroter le `0001-agentic-development.md`
du template après eux.

Ensuite, dans le nouveau projet : `cd ../mon-app && python3 tools/doctor.py`.

Avant `/flow-start`, ces lignes `warn` sont **normales** — `/flow-start` ou une étape suivante les lève :

| Avertissement | Pourquoi | Levé par |
|---|---|---|
| `project charter: to fill in .ai/project.md (…)` | les `{{…}}` sont remplis depuis la découverte | `/flow-start` |
| `stack: not decided` | pas de `--stack` | `/flow-start` (`tools/stack.py apply`) |
| `provider opencode-go: connect it in OpenCode` | non vérifiable par un script | `/connect` dans OpenCode — à ignorer si tu n'utilises que Claude Code |
| `mcp graphify: graph missing` | graphe pas encore construit | `graphify update . && graphify hook install` (optionnel) |
| `branch protection on main: not readable` | pas de remote ou pas encore de protection | protection de `main` (checklist ci-dessous) |

Tout `FAIL` doit être corrigé avant de continuer.

## 2. `/flow-start` — découvrir, valider, décider (environ une heure)

À lancer dans ton outil agentique (`$flow-start` dans Codex). Une question à la fois, chacune avec
une recommandation ; « ok » est une réponse valable.

1. **Premier regard** — `tools/discover.py` et `tools/stack.py detect` : vide, docs seules ou code ;
   langages, frameworks, stockage, messaging, infra, CI, docs, ADR, règles d'agents existantes,
   remotes git, clés de tickets dans les commits (indice de Jira ou d'un autre tracker).
2. **Sources** — tu choisis ce qui est lu en plus, en lecture seule :

   | Source | Connexion |
   |---|---|
   | Autres dossiers (specs, exports, code legacy) | MCP `filesystem` sur les dossiers que tu nommes |
   | Dépôts voisins | clonés à côté de celui-ci, `tools/discover.py ../<repo>` |
   | Jira / Confluence | MCP `atlassian` (OAuth) |
   | Issues et projets GitHub / GitLab | MCP `github` / `gitlab` (OAuth ou jeton lecture seule) |

   Activer une source = `enabled: true` dans `.ai/mcp.yaml` (le lead le fait avec ton accord),
   `python3 tools/agents_sync.py`, redémarrer l'outil, se connecter. Ne connecte que ce que tu
   acceptes d'envoyer au provider LLM ; aucun ticket ni page n'est jamais écrit.
3. **Rapport de découverte** — `docs/discovery/README.md` : chaque constat avec sa source et un statut
   (`detected`, `inferred`, `unknown`).
4. **Tu valides** chaque groupe — stack, architecture, livraison, conventions, fonctionnel, données —
   en confirmant ou corrigeant.
5. **Questions stack** — versions, legacy, ce qui ne doit pas changer, hébergement, contraintes.
6. **Questions fonctionnelles** — utilisateurs, fonctionnalités, règles métier, hors périmètre,
   premiers items (depuis le tracker s'il est connecté) ; `/flow-retro` proposé pour les modules sur
   lesquels tu vas construire.
7. **Pas encore de stack** — après le brief fonctionnel, deux ou trois options de stack avec
   compromis et recommandation ; tu choisis.
8. **Application** — `tools/stack.py apply` (commandes + toolchain CI), stack pack (à partir de
   `.ai/stacks/generic.md` pour toute stack sans pack), charte, guardrails, règles reprises des
   anciennes instructions d'agents, premiers ADR (`proposed`, c'est **toi** qui les acceptes),
   références :
   - code existant → `.ai/references/README.md` liste les fichiers qui montrent « la manière » ;
   - projet neuf → le plan du walking skeleton est préparé.

Checklist avant de continuer :

- [ ] `docs/discovery/README.md` validé ; plus aucun `{{…}}` dans `.ai/project.md` ; `doctor.py` sans `FAIL`.
- [ ] Chaque ligne du tableau Commands tourne en local (au minimum `unit tests`).
- [ ] ADR de stack acceptés ; `guardrails.md` décrit ce projet, pas l'exemple.
- [ ] Protection de branche : check obligatoire `flow-agents` + revue code owners (GitHub), ou branche
      protégée + pipelines obligatoires + approbation code owners (GitLab).

## 3. Projet neuf : le walking skeleton

```bash
python3 tools/gate.py approve docs/plans/<date>-walking-skeleton plan   # toi, dans un terminal
/flow-run
```

La plus fine tranche de bout en bout du premier cas d'usage — scaffold et toolchain, puis domaine +
persistance + point d'entrée, puis test d'intégration, README et références — verte en CI. Ses
fichiers deviennent les références que chaque tâche suivante imite. C'est le seul plan dont les
tâches peuvent ne pas avoir de référence.

## 4. Le pilote — les 3 à 5 items suivants

Des items réels et variés : un fix (`short`), une feature (`normal`), quelque chose qui touche aux
permissions ou aux données (`sensitive`). Pour chacun : `/flow-spec` → `/flow-plan` → approbation →
`/flow-run` → `/flow-review` → merge → `/flow-close`. Chacun porte un `metrics.yaml` ; à la clôture
tu donnes minutes, coût et résultat. Ensuite `python3 tools/metrics.py` et un REX sur le pilote
(`docs/METRICS.md`) : garder la cérémonie là où elle a payé, l'alléger là où elle n'a pas servi.
