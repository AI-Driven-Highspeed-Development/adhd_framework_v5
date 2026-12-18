---
name: skill-format
description: >
  What does a correct skill look like, for a procedure skill and for a
  pattern skill? Use when creating, editing, renaming or reviewing anything
  under .agents/skills/ - a SKILL.md, its frontmatter (name, description,
  metadata category, requires, gates, applies-to), its sections, or the
  references/, scripts/ and assets/ beside it - including a gate script, the
  commit hook that runs the gates, and the CI workflow that runs the hook.
metadata:
  category: dev-pattern
  version: "4"
  requires: ""
  gates: "check_skill, check_gates"
  applies-to: ".agents/skills/**, .githooks/pre-commit, .github/workflows/**"
---

# Skill format

## When
Any work on a file under `.agents/skills/`: writing a new skill, editing one, renaming one, moving a rule between a procedure skill and a pattern skill, or reviewing a diff that touches either. The procedures for writing them are `author-skill` for procedure skills and `author-pattern` for pattern skills; both require this pattern. The whole contract, field by field, is [references/frontmatter-and-structure.md](references/frontmatter-and-structure.md), and it follows the open Agent Skills specification at https://agentskills.io/specification.

## The way
One folder per skill, under one of six category folders named `<area>-<kind>`:

```
.agents/skills/
├── dev-procedure/create-module/
│   └── SKILL.md            # steps, verb-first name
└── dev-pattern/module-shape/
    ├── SKILL.md            # a shape, named for the thing
    ├── scripts/verify_modules.py   # its gate
    └── assets/fixtures/    # legal and illegal trees
```

- **Which kind:** a rule still true of a finished thing nobody is working on goes in a pattern skill; a rule about order, asking, or when to stop goes in a procedure skill. A procedure that makes or edits a kind of thing lists that thing's pattern skill in `requires` instead of restating it.
- **Procedure frontmatter** - a verb from the closed set, and a description saying what and when:

```yaml
name: create-module
description: >
  Use when adding a module to the tree under modules/, at any depth, ...
metadata:
  category: dev-procedure
  version: "3"
  requires: "module-shape, charter-format, composition-root-shape, author-agents-md, generate-registry"
  gates: "verify_modules,check_agents_md,generate_registry"
```

- **Pattern frontmatter** - the description opens with the question the pattern answers, and `applies-to` says where it binds:

```yaml
name: module-shape
description: >
  What does a correct module look like on disk and at its edges? Use when ...
metadata:
  category: dev-pattern
  version: "1"
  requires: ""
  gates: verify_modules
  applies-to: "modules/**"
```

- **Sections** - procedure skills: When, Steps, Edge cases, DONE means. Pattern skills: When, The way, Smells, Related, DONE means. A skill owning a gate adds Coverage.
- **Scaffolds to copy:** [assets/procedure-SKILL.md.tmpl](assets/procedure-SKILL.md.tmpl) and [assets/pattern-SKILL.md.tmpl](assets/pattern-SKILL.md.tmpl). Every template in any skill's `assets/` follows the reference file's rule for templates: a comment header saying how to fill it, and placeholders in double underscores.
- **Gate scripts, the commit hook and the CI workflow** share one contract - standard library only, a path argument, exit codes, `FAIL` lines, one hook line per gate ending in `|| fail=1`, and a workflow that runs the hook instead of naming gates - written out in the reference file's section Gate scripts and the suite that runs them.

## Smells
Caught by `check_skill`:

- `name ... != directory name`, a title or name left over from a rename.
- A procedure name whose first word is not in the closed verb set.
- A missing or unknown `metadata.category`, or one that disagrees with the folder; an unknown metadata key; a non-standard top-level key.
- `no gates`, or `requires unknown skill`.
- A pattern skill with no `applies-to`, a description that does not open with a question, or a missing section; a procedure skill carrying `applies-to`.
- A `dev-*` framework skill carrying `metadata.module`, or any skill whose `metadata.module` is not a legal module path under `modules/`.
- `metadata.hooks` on a `dev-*` or pattern skill, or naming an unknown or duplicate stage outside the closed set `before-work`, `implement`, `after-work`.
- A pattern skill's name written bare in another skill's body, neither in its `requires` nor as a link.
- A body over 500 lines.
- A template placeholder, such as `__THE_SITUATION__`, left in the skill made from a scaffold.

Caught by `check_gates`, each as a FAIL line:

- `gate` - a `metadata.gates` entry with no script behind it.
- `suite` - a gate script that a skill names but neither the commit hook nor CI runs.
- `gate-home` - the commit hook runs a script from a procedure skill as a gate. Move the check into the pattern skill for the thing it checks; a procedure's own generator runs in the hook only in `--check` mode.
- `hook-line` - a hook line running a skill script without `|| fail=1`.
- `hook-missing` - a hook line naming a skill script whose file does not exist.
- `workflow` - a CI workflow naming a script the hook already runs.
- `stdlib` - a script the suite runs importing something outside the Python standard library.
- `docstring` - a pattern skill's script whose docstring does not name that pattern skill.
- `orphan-skill` - a skill whose `metadata.module` names a module path that is absent from the repository.

Caught by the gate self-tests in run-tests: a suite script that does not print its usage and exit 2 when called without its path argument.

Review's job:

- A description too vague to trigger on, or one that describes the skill without saying when to use it.
- `gates` naming an unrelated checker to fill the field.
- A procedure restating a shape its required pattern already fixes.
- A citation to another skill's step number, or a skill restating what a script does internally.
- One skill doing two jobs - its description needs an "and" between them.
- A gate whose `FAIL` lines say what is wrong but not what to do.

## Related
- [module-shape](../module-shape/) - the pattern skill used as the example above; it shows a pattern skill owning a gate and fixtures.
- [charter-format](../charter-format/) - the same kind of contract, for AGENTS.md files.
- [composition-root-shape](../composition-root-shape/) - named in the create-module excerpt above; the first pattern skill written.

## Coverage
`check_skill` walks every `SKILL.md` two levels under the skills root it is given - `<category>/<name>/SKILL.md` - and checks the frontmatter contract, the name against its directory and the closed verb set, the category against its folder, the required sections per kind, the body budget, that every `requires` name exists, that `gates` is present, that `metadata.module` is absent from `dev-*` skills and is a legal module path elsewhere, that `metadata.hooks` appears only on `ops-procedure` and `domain-procedure` skills with unique values from `before-work`, `implement`, `after-work`, that pattern-skill names in a body are required or linked, and that no template placeholder is left outside code. Pointed at one skill folder, it checks that skill and reads its neighbours only for names. It does not read `references/`, `scripts/` or `assets/` contents, and knows nothing outside the skills tree.

`check_gates` reads the `metadata.gates` and `metadata.module` of every skill two levels under `.agents/skills/` in the repository it is given, plus the commit hook and every CI workflow. It checks that each name other than `review` resolves to `<skill>/scripts/<name>.py` or `.sh`, that the script's path appears in the hook or a workflow, that every script the hook runs from a procedure skill runs with `--check`, and that every skill declaring `metadata.module` has that module path present in the repository. It reads each hook line that runs a skill script for file existence and `|| fail=1`, each workflow line for a script the hook runs, and the imports of every Python script the hook or a workflow runs, allowing the standard library and files beside the script, and the docstring of each such script under a pattern skill for that skill's name. It confirms a script is invoked, not that it checks what its skill claims; that is what the gate self-tests in run-tests prove.

## DONE means
- `python3 .agents/skills/dev-pattern/skill-format/scripts/check_skill.py .agents/skills` exits 0 with every skill counted, and
- `python3 .agents/skills/dev-pattern/skill-format/scripts/check_gates.py .` exits 0, and
- the diff shows none of the review-only Smells.
