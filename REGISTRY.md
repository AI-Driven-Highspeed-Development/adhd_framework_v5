# REGISTRY.md - generated index (do not edit by hand; regenerate: `python3 .agents/skills/dev-procedure/generate-registry/scripts/generate_registry.py . --write`)

_generated: 2026-12-02 13:46_

## Modules

| path | kind | charter | note |
|---|---|---|---|

## Who imports whom

What each binding and entry imports, and which of them import each operation.

| binding or entry | imports |
|---|---|
| - | - |

| operation | imported by bindings and entries |
|---|---|
| - | - |

## 應當 warnings

Structure that ought to change. They never fail a commit; a binding's charter keeps one by naming it under Kept warnings with the reason.

| module | warning | detail | kept |
|---|---|---|---|
| - | - | none | - |

## Skills

Procedure skills. Read this table before starting work; open the SKILL.md of anything that matches the task. Pattern skills are listed under Patterns below.

| name | category | version | gates | what it is for |
|---|---|---|---|---|
| author-agents-md | dev-procedure | 6 | check_agents_md,framework_set | Use when creating or editing any AGENTS.md file in this repo - the repo root constitution or any module charter (any nesting depth; modules hold... |
| author-blueprint | dev-procedure | 8 | check_blueprint_format | Use when starting a new blueprint for design work, writing a topic spec, or updating a blueprint's progress - the procedure for everything under... |
| author-delegate | dev-procedure | 4 | check_models,check_worker_file,generate_registry,review | Use when a model endpoint is added or changes, when a worker is added to the machine folder, or when a worker's stamp changed and it has to be probed... |
| author-pattern | dev-procedure | 3 | check_skill, check_gates, check_cif_references, generate_registry, review | Use when writing, changing or removing a pattern skill - a skill under .agents/skills/<area>-pattern/ that fixes the shape one kind of thing takes in... |
| author-skill | dev-procedure | 4 | check_skill | Use when creating or revising a procedure skill anywhere under .agents/skills/<area>-procedure/. |
| create-module | dev-procedure | 5 | verify_modules,check_agents_md,generate_registry, land_module | Use when adding a module to the tree under modules/, of any kind and at any depth, or when deciding whether a new thing is a module at all and which... |
| generate-gitignore | dev-procedure | 1 | generate_gitignore, check_gitignore | Use when the root .gitignore has no framework block yet, when the block's seed has changed, when a commit is refused because the block is stale, or... |
| generate-registry | dev-procedure | 2 | generate_registry | Use when anything REGISTRY.md lists has changed - a module, a skill, a gate, a pattern, a blueprint status - or when a gate reports REGISTRY.md stale. |
| implement-by-subagent | dev-procedure | 4 | check_task_file,check_worker_file,review | Use when a piece of work reads much and returns little, or must run isolated, or several pieces can run at once - the procedure for handing one task... |
| implement-code | dev-procedure | 7 | check_skill,check_gates,check_agents_md,verify_modules,generate_registry,check_cif_references,check_blueprint_format,check_env_reads,check_config,generate_gitignore,check_gitignore | Use when implementing code changes in this repo - the standard implementation procedure: read and question the request/blueprint, the before half of... |
| run-tests | dev-procedure | 2 | run_gate_tests | Use when a change's blueprint or the user request asked for tests, or the user asks to run tests directly. |
| sancheck-impl | dev-procedure | 6 | review | Use on every change, before and after implementing - the sanity check. |
| verify-fresh-reader | dev-procedure | 2 | review | Use ONLY when the user asks for it by name. |

## Gates

| gate | script | named by |
|---|---|---|
| check_agents_md | .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py | author-agents-md, charter-format, create-module, implement-code |
| check_blueprint_format | .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py | author-blueprint, blueprint-format, implement-code |
| check_cif_references | .agents/skills/dev-pattern/citation-format/scripts/check_cif_references.py | author-pattern, citation-format, implement-code |
| check_config | .agents/skills/dev-pattern/composition-root-shape/scripts/check_config.py | composition-root-shape, implement-code |
| check_env_reads | .agents/skills/dev-pattern/composition-root-shape/scripts/check_env_reads.py | composition-root-shape, implement-code |
| check_exchange | .agents/skills/dev-pattern/module-exchange/scripts/check_exchange.py | module-exchange |
| check_gates | .agents/skills/dev-pattern/skill-format/scripts/check_gates.py | author-pattern, implement-code, skill-format |
| check_gitignore | .agents/skills/dev-pattern/gitignore-format/scripts/check_gitignore.py | generate-gitignore, gitignore-format, implement-code |
| check_models | .agents/skills/dev-pattern/models-format/scripts/check_models.py | author-delegate, models-format |
| check_skill | .agents/skills/dev-pattern/skill-format/scripts/check_skill.py | author-pattern, author-skill, implement-code, skill-format |
| check_task_file | .agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py | implement-by-subagent, task-file-format |
| check_worker_file | .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py | author-delegate, implement-by-subagent, worker-file-format |
| framework_set | .agents/skills/dev-procedure/author-agents-md/scripts/framework_set.py | author-agents-md |
| generate_gitignore | .agents/skills/dev-procedure/generate-gitignore/scripts/generate_gitignore.py | generate-gitignore, implement-code |
| generate_registry | .agents/skills/dev-procedure/generate-registry/scripts/generate_registry.py | author-delegate, author-pattern, create-module, generate-registry, implement-code |
| land_module | .agents/skills/dev-procedure/create-module/scripts/land_module.py | create-module |
| review | (judgement - no script by design) | author-delegate, author-pattern, implement-by-subagent, sancheck-impl, verify-fresh-reader |
| run_gate_tests | .agents/skills/dev-procedure/run-tests/scripts/run_gate_tests.py | run-tests |
| verify_modules | .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py | create-module, implement-code, module-shape |

## Patterns

Pattern skills. Before solving anything that smells recurring, find the question you are asking here; open the SKILL.md of a match and use it as-is.

| answers | pattern | category | applies to | enforced by | when to use it |
|---|---|---|---|---|---|
| What does a correct blueprint folder look like, file by file? | blueprint-format | dev-pattern | `blueprints/**` | check_blueprint_format | Use when creating, editing or reviewing anything under blueprints/ - a new folder, a 00-VISION, 01-ARCHITECTURE or 90-STATUS file, a numbered topic... |
| What does a correct charter look like, at the repository root and in a module? | charter-format | dev-pattern | `AGENTS.md, modules/**/AGENTS.md` | check_agents_md | Use when creating, editing or reviewing any AGENTS.md - the root constitution with its verbatim framework block and project part, or a module charter... |
| How does an agent-facing file point at a rule, a file or a check so that the pointer fails loudly when its target changes? | citation-format | dev-pattern | `AGENTS.md, modules/**/AGENTS.md, .agents/skills/**, blueprints/**` | check_cif_references | Use when writing or reviewing a link, a law citation, a quote of the root charter or a skill name in any AGENTS.md, SKILL.md, skills references file... |
| What does a correct entry look like - the one file that reads settings and secrets, builds modules with them and starts a process? | composition-root-shape | dev-pattern | `modules/**, project/config/**, .env.example` | check_env_reads, check_config | Use when wiring a module into a product, writing or reviewing a file in modules/_entries/, adding a value that differs between installations (an... |
| Which files does git ignore, and where is each ignore rule written, so that no secret, runtime data or large download is ever committed? | gitignore-format | dev-pattern | `**/.gitignore` | check_gitignore | Use when adding, editing or reviewing any .gitignore - the root file with its framework block, or one inside a module, a module's playground folder... |
| What does a correct model list look like, the two TOML files of the machine folder that say which model endpoints a main agent can call, what each one is, what it costs, and where this machine serves it? | models-format | dev-pattern | `~/.config/adhd/models.toml, ~/.config/adhd/models.local.toml` | check_models | Use when writing, editing or reviewing `models.toml` or `models.local.toml` in the machine folder (by default `~/.config/adhd`, a git clone every... |
| What does a legal module exchange look like - the lockfile that pins an imported module, the manifest that publishes one, and the list that curates them for others to find? | module-exchange | dev-pattern | `adhd.lock, modules/**/list.toml` | check_exchange | Use when writing or reviewing adhd.lock at the repository root, a list.toml in a module folder, publishing a module subtree to another repository, or... |
| What does a correct module look like on disk and at its edges? | module-shape | dev-pattern | `modules/**` | verify_modules | Use when creating, editing, splitting, moving or reviewing anything under modules/ - a new m_, x_, b_, l_ or c_ directory, a file in... |
| What does a correct skill look like, for a procedure skill and for a pattern skill? | skill-format | dev-pattern | `.agents/skills/**, .githooks/pre-commit, .github/workflows/**` | check_skill, check_gates | Use when creating, editing, renaming or reviewing anything under .agents/skills/ - a SKILL.md, its frontmatter (name, description, metadata category,... |
| What does a correct task file look like, the one file a main agent hands a subagent so it knows everything the task depends on? | task-file-format | dev-pattern | `**/*.task.md` | check_task_file | Use when writing, editing or reviewing any *.task.md - a dispatch brief copied from this pattern's template, a task file that failed... |
| What does a correct worker record look like, the one file of a worker's folder in the machine folder, holding the pairs of obstacle and response the runs on this machine have shown about one way of reaching a model endpoint? | worker-file-format | dev-pattern | `.agents/delegate/*/WORKER.md` | check_worker_file | Use when writing, editing or reviewing a `WORKER.md` under the machine folder - the endpoint it reaches, the opening lines, the stamp that decides... |

## Blueprints

| blueprint folder | file | status |
|---|---|---|
| small-model-handoff | 00-VISION.md | draft |
| small-model-handoff | 01-ARCHITECTURE.md | draft |
| small-model-handoff | 10-handoff-format.md | draft |
| small-model-handoff | 11-global-context.md | draft |
| small-model-handoff | 12-model-record.md | draft |
| small-model-handoff | 13-test-plan.md | draft |
| small-model-handoff | 90-STATUS.md | active |
