# Frontmatter and structure contract (deep reference)

The authoritative format is the open Agent Skills specification: https://agentskills.io/specification - a cross-tool standard for bundling procedures where AI agents (and humans) can use them. This file records the parts that matter operationally, plus this repo's own additions to it. When the two disagree, the specification wins; update this file. A tutorial-level intro to the format lives at https://agentskills.io/home.

## Two kinds of skill

- A **procedure skill** is a procedure: numbered steps that end in a DONE line, answering "how do I perform this task?". It lives in `dev-procedure/`, `ops-procedure/` or `domain-procedure/`, and `author-skill` is the procedure for writing one.
- A **pattern skill** is the shape one kind of thing takes in this project - a chosen solution to a recurring problem, or the format of a recurring artifact - shown in code, with what a wrong choice looks like in a diff. It answers "what does a correct one look like?", and it binds whenever that kind of thing is touched, whatever the task. It lives in `dev-pattern/`, `ops-pattern/` or `domain-pattern/`, and `author-pattern` is the procedure for writing one.

Both load the same way - a harness matches the task against the description, and the registry lists both - which is why a pattern is stored as a skill. The folder name, `<area>-<kind>`, says both where a skill applies and which kind it is.

The line between them: a rule that is still true of a finished thing nobody is working on belongs to a pattern skill; a rule about order, asking, or when to stop belongs to a procedure skill. A procedure that creates or edits a kind of thing lists that thing's pattern skill in `requires` and never restates its rules.

## Frontmatter (YAML, between `---` markers)

Standard fields defined by the specification:

- `name` (required): 1-64 chars; unicode lowercase alphanumeric and single hyphens; must not start/end with a hyphen; no consecutive hyphens; MUST equal the parent directory name.
  - Procedure skills are named verb-noun(s) - the name starts with the action, then its object (author-skill, run-tests, create-module); a name that starts with a noun has the grammar backwards and gets renamed before it accrues references. The object must be either a term the system defines once (modules, skills, the context injection files / CIF) or a self-describing compound acting as one big noun - bare vague nouns that could mean several things (references, items, data) fail. Acronyms and short forms of defined terms are sanctioned in names (CIF, impl for implementation): an unfamiliar or clipped token honestly signals "this is a defined term - check its definition", where familiar-generic wording gets falsely understood.
  - Pattern skills are named for the solution or the thing whose shape they fix (`composition-root-shape`, `module-shape`), with no verb rule. Other skills cite a pattern by this name, so a rename updates every citation, and a removed pattern's name is never given to a different one - an old citation would then lead to the wrong solution.
- `description` (required): 1-1024 chars, non-empty. Agents load only name+description at startup (progressive disclosure stage 1: "discovery"); the body loads when the task matches ("activation"); files load only when a step names them ("execution"). A vague description = a skill that never gets activated.
  - A procedure skill's description says what the skill does AND when to use it, with specific keywords.
  - A pattern skill's description opens with the one question a reader asks when they have this problem, ending in `?`, then "Use when" and the situation plus the code words that signal it (`os.getenv`, `modules/_entries/`). The registry's Patterns table shows the question and the first sentence after it.
  - A pattern skill kept while nothing uses it says so in the sentence right after its question, with the reason it is kept, so both the harness and the registry row show it.
- `license`, `compatibility`, `allowed-tools` (optional, standard). `compatibility` only when the skill has real environment requirements (system packages, network access); `allowed-tools` is experimental and support varies by harness.

Where this repo adds its own fields: the standard `metadata` map (string values only). Unknown top-level keys might be rejected by strict harnesses, but extra entries inside the standard `metadata` map are ignored safely everywhere:

- `category`: the first folder level under `.agents/skills/`, one of the six `<area>-<kind>` names: `dev-`, `ops-` or `domain-` followed by `procedure` or `pattern`. The areas mean: `dev` for working on the codebase itself (modules, charters, structure); `ops` for running and maintaining a deployment (services, restarts, releases, backups); `domain` for one product area's own workflows rather than repo structure.
- `version`: quoted integer string, e.g. "1". Bump on procedure-breaking edits, not on typo fixes; for a pattern skill, when a required part of The way changes, since every place following it then has to change too.
- `applies-to`: pattern skills only, and required there - a path glob for where the pattern binds, such as `modules/**`.
- `module`: optional, allowed on `ops-*` and `domain-*` skills (both procedures and patterns) and forbidden on `dev-*` framework skills - the module path under `modules/` (for example `modules/<module_path>` or `modules/_entries/e_<name>.py`) that this skill travels with. A skill bound to a module lands, updates and leaves with it under `create-module`, and `check_gates` fails `orphan-skill` if that module path is absent from the repository.
- `hooks`: optional, allowed only on `ops-procedure` and `domain-procedure` skills (forbidden on `dev-*` and `*-pattern`) - a comma-separated subset of the closed workflow-stage set `before-work`, `implement`, `after-work`. `generate_registry` projects declared hooks into the `Workflow hooks` table of `REGISTRY.md`, so optional module procedures attach to standard framework stages without editing `dev-*` skills; a hooked procedure never overrides the root charter's Part I.
- `requires`: comma-separated skill names whose know-how this skill builds on. Every named skill must exist somewhere under `.agents/skills/`; cycles are forbidden.
- `gates`: comma-separated names of machine checks that must pass before anyone may claim the skill's work is done, or the single literal value `review` when the skill produces a judgement no script can make. Every named gate must be runnable by the person or agent claiming completion. `review` is an explicit and valid entry; naming an unrelated checker (such as the skill format gate) to populate the field creates misleading claims of automated verification. This field implements the "prose tells, tools verify" principle, so it must accurately represent how completion is evaluated. A pattern skill names the gate script in its own `scripts/`, or `review` when no script can see any of its Smells.

Skill names are globally unique across categories. Clients key their skill catalog by `name`, and a project's skills all project into one namespace at discovery time, so two skills sharing a name in different category folders shadow each other silently.

## The closed verb set

A procedure skill's name starts with a verb from this list and nowhere else. The gate rejects anything outside it.

| Verb | The skill's output is | Examples |
|---|---|---|
| `verify` | a verdict on a named artifact reached by review - a verdict a script can reach is a pattern skill's gate instead | `verify-fresh-reader` |
| `sancheck` | a verdict on a moment in the workflow rather than on an artifact - a broad judgement review of whether work should start or is finished | `sancheck-impl` |
| `author` | a new or revised context injection file, blueprint or README - prose someone reads | `author-skill`, `author-blueprint` |
| `create` | a new module or piece of machinery - structure someone runs | `create-module` |
| `generate` | a file written by tooling and never hand-edited | `generate-registry` |
| `run` | the result of executing machinery that already exists | `run-tests` |
| `implement` | changed code, by the repo's standard procedure | `implement-code` |

**`sancheck`** is this repo's coinage, short for sanity check: a wide-angle review that asks whether the work in hand is the right work, as opposed to `verify`, which holds one artifact against one contract. The distinction is what the two verbs buy - the blueprint format gate can tell you a file is legal while the blueprint it describes is the wrong blueprint, and that second question is a `sancheck`.

The point of closing the list is not to have few verbs - four of these seven have a single member. It is that adding an eighth is a deliberate edit to this table that a gate refuses until it happens, which is what did not occur when `lint-`, `write-` and `add-a-` each arrived alone and unnoticed.

A gate script is named for what it does - `check_skill.py`, `verify_modules.py` - and not after the skill that holds it, which is named for its job or its solution.

## Directory vocabulary (fixed)

```
<category>/<skill-name>/
├── SKILL.md            # required - the procedure, or the pattern
├── references/         # deeper docs, loaded on demand
├── scripts/            # executable helpers (deterministic, documented deps)
└── assets/             # copy-sources: templates, schemas, fixtures
```

These four entries are the whole vocabulary; adding a fifth kind of top-level entry needs this contract amended first. Keep file references one level deep from SKILL.md (specification recommendation). Scripts are Python-stdlib-only unless documented, with clear error messages and no side effects beyond their stated purpose.

A gate script lives in the `scripts/` of the pattern skill for the thing it checks, because a gate inspects a finished thing and never the steps that made it. A procedure skill's `scripts/` holds tools that do work, such as a generator; when the commit hook runs one, it runs it only in `--check` mode, comparing what the tool would write with what is committed. `check_gates` fails any other procedure script in the hook.

## Gate scripts and the suite that runs them

Every claim of done cites a gate's output, so every gate behaves the same way and a reader can trust any of them without reading its code:

- **Standard library only.** A gate runs in a fresh clone before any environment is installed; it may import a file beside it in the same `scripts/` folder.
- **One path argument, the repository root.** Called without it, the script prints its docstring and exits 2.
- **Exit 0 when clean, 1 on violations.** One line per problem, `FAIL <label> <path>: <reason>` - the label naming the kind of finding may be left out by a gate with a single kind - with `:<line>` after the path when there is one, and a reason that says what to do. `WARN` lines report without failing. The last line is a summary with counts.
- **`assets/fixtures/` is skipped** when walking the real repository and checked when the script is pointed at a fixture tree.
- **The docstring names the pattern skill that owns the script**, so a reader holding the script can find the rules it enforces, and says what each `FAIL` label means.

The commit hook `.githooks/pre-commit` is the suite: one line per script, each ending in `|| fail=1` so that every gate runs even after one fails, and one closing message saying green or failed. A CI workflow runs `bash .githooks/pre-commit` and the gate self-tests, and names no gate script itself, so the suite is listed in one place:

```yaml
      - name: gate suite
        run: bash .githooks/pre-commit
      - name: gate self-tests
        run: python3 .agents/skills/dev-procedure/run-tests/scripts/run_gate_tests.py .
```

The skills tree has no charter of its own. Category meanings and tree conventions live in this contract and nowhere else, because a charter here would be a third kind of charter that no gate recognises - and the one that used to exist held orientation duplicating the root charter plus rules that belonged in this file.

A template in `assets/` - a file meant to be copied and filled in, named `<target name>.tmpl` - opens with a comment saying where the copy goes and how to fill it, and marks each thing to fill with a placeholder: double underscores around text that opens with a capital letter. A short value is written `__MODULE_NAME__`; a passage of prose is written as guidance, `__One lead line saying what is wrong today.__`. Python's own double-underscore names are lower case, so they never read as placeholders. A file made from a template keeps no placeholder: `check_skill`, `check_agents_md` and `check_blueprint_format` fail one left outside fenced code and inline code in the files they read, which is why a skill may quote a template inside a code fence or name a placeholder in backticks.

A gate's fixtures are committed under the owning skill's `assets/fixtures/`, because a fixture whose whole job is to be obviously wrong has to be readable and runnable by hand. A fixture that is itself a skill is stored as `SKILL.md.fixture` and renamed in a temporary copy at test time, because harnesses scan everything under `.agents/skills/` for `SKILL.md` and would offer a broken fixture to agents as a real skill. The exception is a fixture that would need a copy of the framework seed or of another gate's script: those are assembled in a temporary directory at test time, since a committed copy of the seed is precisely the drift this framework exists to prevent. Gates skip `assets/fixtures` when walking the real repo and check it when pointed at one directly, so a deliberately broken fixture cannot break the build it exists to test.

## Progressive disclosure budget

- Metadata (~100 tokens) - always loaded. Keep the description tight.
- Body (< 5000 tokens, < 500 lines) - loaded on activation.
- references/scripts/assets - loaded only when a step names them.

## Body house sections

The `# <Title>` must be the skill's own name in prose form: a title left over from an earlier name is the cheapest possible signal that a rename went half-done. `## DONE means` must cite verifiable evidence (gate output, file diffs, counts) - verbal claims of completion do not count in this repo.

Procedure skills: `# <Title>` / `## When` / `## Steps` / `## Edge cases` / `## DONE means`. `## When` and `## DONE means` are checked mechanically by the gate script.

Pattern skills, all five named sections checked mechanically:

- `## When`: the situation, concrete enough that a reader can tell whether their task is in it.
- `## The way`: the solution as real code or an excerpt of real code, saying which parts are required. A solution described but not shown gets copied wrongly. A whole starting file goes in `assets/` and is linked from here.
- `## Smells`: what choosing wrongly looks like in a diff, saying which ones the gate catches and which stay review's job.
- `## Related`: related pattern skills as links, or "None yet."
- `## DONE means`: the gate command exits 0, and the diff shows none of the Smells.

A pattern skill is a context injection file, so it cites laws and charter rules by number or name and never restates them.

A skill that owns a gate carries one more section, `## Coverage`: the paths that gate walks, stated plainly. Coverage sections exist so the union of all gates can be compared against the repo - a file covered by no gate must be a written exemption rather than an oversight, and the only way to see that is for each gate to say what it looks at. Repo-level exemptions live in the root charter's enforcement section.

Content rule - one job per skill: a skill covers one procedure or one shape, and its name says which. When a skill's description requires an "and" joining two distinct jobs, split it into two skills so that gate checks and error reporting remain distinct and unambiguous.

Content rule - citations: cite another skill by its name, never by its step numbers, and never restate what a bundled script does internally. Step numbers renumber whenever a procedure is edited, and no gate can catch a citation that points at a step that moved. Script behaviour is single-sourced in the script's own `--help`; a skill invokes the script and interprets its FAIL lines.

Content rule - naming a pattern skill: a skill's text names a pattern skill in one of two checked forms. Either the name is also listed in the skill's `requires`, which `check_skill` verifies exists, or the skill links to the pattern's folder somewhere in its text, which `check_cif_references` verifies resolves. A name with neither is a bare name, and `check_skill` fails it: after the pattern is renamed, nothing would point at the file still carrying the old name. With either, the rename breaks a check that names this file, and fixing it means reading the file's other mentions too. Use `requires` when the skill cannot be followed without the pattern, and a link when it only points the reader at it. A general "which patterns apply here" step still reads the Patterns table in REGISTRY.md instead of listing names, so that a pattern added later is found; build-type skills carry that step early.

## Checker

`scripts/check_skill.py` (Python stdlib only, no external dependencies) validates the mechanical parts of this contract for the YAML subset this repo uses. The specification also points at an official validation library ("skills-ref") - if that ever disagrees with the bundled checker, the official one wins and the checker gets fixed.
