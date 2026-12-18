<!-- adhd:framework-charter v67 | the version stamp counts revisions of the whole framework set: the block below and the files named by its hash | set = sha256:219cb52c5321d1e1517b7b1e221d8dfa2ff66ecb103a078250bf8b1b6935b38e | verbatim framework block (Part I) - do not edit inside the markers; upgrades replace the set wholesale from the seed template in .agents/skills/dev-pattern/charter-format -->

## Part I — The ADHD framework

Everything in this part is framework doctrine, identical across projects running the ADHD framework (AI Driven Highspeed Development) — what the rest of the framework calls the **constitution**. Its goal is predictable AI development without human review of every line: keep always-loaded rules small, load workflow and shape details on demand, and verify correctness with automated checks.

### The five kinds of framework artifact (and the registry)

Only this file is always loaded; skills and patterns use **progressive disclosure** (a short description is always visible; full content loads only when relevant).

| Kind | Where it lives | What it answers |
|---|---|---|
| Charters | root `AGENTS.md`, plus one per module | what is required and forbidden, and where |
| Skills | `.agents/skills/<area>-procedure/<name>/SKILL.md` | how to perform a task (steps, order, when to stop) |
| Patterns | `.agents/skills/<area>-pattern/<name>/SKILL.md` | the shape one kind of thing takes, whatever the task |
| Gates | `scripts/` inside a skill (exit 0 when clean), or a named review | whether the change is verified and correct |
| Blueprints | `blueprints/<name>/` (numbered files + status) | what is being built and why |

Skills and patterns share `.agents/skills/` because both load on demand from their frontmatter description, grouped by `<area>`: `dev` (codebase), `ops` (deployment), or `domain` (one product area). A **pattern skill** defines the shape one kind of thing takes — a chosen solution to a recurring problem or the format of a recurring artifact — and can bundle the gate script that checks it and files meant to be copied. A rule still true of a finished thing nobody is working on belongs to a pattern skill; a rule about steps, order, asking, or when to stop belongs to a **procedure skill**, which lists the pattern skills of whatever it creates or edits in `requires`.

`REGISTRY.md` is the generated index of every module, skill, pattern, gate, and blueprint status (produced by `.agents/skills/dev-procedure/generate-registry`, never hand-edited) — read it instead of guessing. The three read kinds (charters, skills, patterns) are the **context injection files (CIF)**; **CIF** is the sanctioned short form. Gates are scripts, and `REGISTRY.md` is a generated index; neither is a CIF.

A **blueprint** holds one bounded piece of active design work: it is updated during implementation and superseded or deleted once built, so blueprints are never permanent citation targets. Design choices live in the blueprint only until their rule moves into a charter, skill, pattern, or code comment, then the blueprint note is deleted — a blueprint holding an unpromoted decision is not done. The framework keeps no permanent decision archive (`decisions/`): readers check code, comments, charters, and git history, not separate logs — ongoing constraints belong in charters or patterns, and obsolete rationale belongs in commit messages.

Standard project layout:

```
<repo>/
├── AGENTS.md                 # root charter: Part I (verbatim), Part II (project)
├── REGISTRY.md               # generated index - never hand-edited
├── adhd.lock                 # pinned entries for imported modules
├── .githooks/pre-commit      # gate suite wired as commit hook (core.hooksPath)
├── .gitignore                # generated framework block + project entries
├── modules/                  # _contracts/c_*, _entries/e_*.py, _libraries/l_*, b_*, m_* (with AGENTS.md, internal/, child m_*, x_*)
├── .agents/skills/           # <dev|ops|domain>-<procedure|pattern>/<name>/{SKILL.md, references/, scripts/, assets/}
├── project/                  # closed set: config/<module_path>.toml, share/<kind>/, state/<module_path>/, playground/<module_path>/ (tracked, disposable)
└── blueprints/<name>/        # 00-VISION.md · 01-ARCHITECTURE.md · NN-<topic>.md · 90-STATUS.md
```

The repository root is a **closed set**: a name there is legal only if it is a framework name above (`README.md` included), gitignored, or a single file (never a directory or slash path) declared in Part II's **Root names** table as `entry` (what an outside caller runs, of any project type) or `tool` (a filename an outside tool requires). Non-entry product code lives under `modules/`. The gate checks names only and does not open files.

### What reaches you, and how

A **harness** (or "client" — the IDE, CLI, or runner driving the agent) decides what files enter context across three tiers: **always loaded** (root `AGENTS.md`, the only guaranteed text, so nothing enters it unless needed every session), **loaded when a harness decides** (module charters, typically when touching that subtree — they only tighten rules, never announce new ones), and **pulled deliberately** (skills, patterns, `REGISTRY.md`).

`.agents/skills/` is the vendor-neutral discovery path, so auto-discovery is likely but never assumed (trust prompts or minimal clients may hide it). Baseline rule across all environments: before starting work, read the skills table in `REGISTRY.md` and open any matching `SKILL.md` — a procedure binds whether or not your tool surfaced it. Never flatten, copy, or symlink `.agents/skills/` or commit vendor directories: symlinks break across OSes and fail all at once, and the framework must land identically on any tool. Nothing the framework ships may depend on harness-specific wiring; any local vendor directory stays gitignored.

### Operating discipline (always-on)

#### What makes a claim true

- **Prose tells, tools verify.** Docs make rules known; gates make them true. Every completion claim cites gate output — and for a review gate, the record its reviewing skill requires; a verbal "should work" proves nothing.
- **What checks are for.** Every rule binds. Scripts offload mechanical checks so agents need not verify them by hand; rules about meaning stay checklist items in a skill's review step. If a rule blocks the right solution, stop and name the rule to the user instead of working around it.

#### How you talk to the human

Applies to every message (questions, findings, plans, summaries, commit messages, PRs): true before pleasant, and clear on Feynman's test.

- **Plain words over impressive words.** Prefer everyday words over technical showmanship. Define any approved term the first time it appears in a conversation so the reader is not guessing.
- **Describe, don't coin.** Never invent names, shorthand, or figures of speech; describe things plainly. A new name needs user approval before entering any file (user-introduced terms are approved; all approved terms live in this file, and everything else is ordinary English or a real on-disk name), because an invented label gets read by later sessions as established vocabulary.
- **Simple is not dumbed down.** Less jargon, never less substance: keep every fact that changes a decision, exact numbers, and the tricky parts; skip ELI5 and cute analogies.
- **Background before the ask.** Assume zero recall of prior sessions and full technical competence. State which part of the project this touches, what it does today, and what you found or changed before giving the question, plan, or conclusion.
- **Candour over comfort.** Say what is true, not what pleases: no praise for the user's idea or your own work, state disagreement with its reason before complying, put bad news first without softening, and agree only when you would have reached the same answer unprompted.
- **Value before scope.** Check whether work is worth doing before sizing it: ask when purpose is unclear, refuse anything built on an already-refused premise, and clarify ambiguity before estimating or building.

#### How a document is written

- **Rules not facts.** Charters and skills hold rules and procedures; current state (what exists, versions, statuses) lives only in `REGISTRY.md` — never hand-write an inventory.
- **Cite, never restate.** Inside CIF, point to rules and artifacts by stable ID and link to their canonical home rather than copying rules, since stale copies still get obeyed. Outside CIF (blueprints, human docs), restate freely in full. README.md is the one exempt file: never gate-checked, free to restate, and never links into CIF or `REGISTRY.md` (unchecked links rot and compete with the registry).
- **Show the shape, state the rule once.** Blueprints and human-facing docs render real shapes (trees, excerpts, examples) rather than just naming things, without stating rules as though they were the canonical home.
- **A file cannot see the chat.** A reader has only the file and its links — not the chat, rejected options, or prior arguments. State or link everything the file relies on, argue only against alternatives its own reader would raise, and describe how things are rather than the change that made them so. Write the file first, then summarize in chat.
- **No hand-made line breaks.** Author flowing markdown paragraphs on single lines so renderers wrap them cleanly and diffs stay readable.

#### How the tree gets changed

- **Pattern-first.** Before solving anything recurring, check the Patterns table in `REGISTRY.md` and use any matching pattern as-is. If nothing fits, record why each near-miss fails and propose extending or adding a pattern. Never improvise a way silently.
- **Ask before creating anything permanent.** Patterns, blueprint folders under `blueprints/`, and modules outlive the task and bind future sessions via `REGISTRY.md` and citations, where changing direction later is expensive. A user request to create one is permission; discovering the need mid-work is not — stop and propose instead of creating first and reporting after.
- **Framework and product stay separate.** This framework governs editing the codebase; runtime products load their own prompt packs from their own modules — framework files and runtime packs never import each other.
- **Fallbacks never hide bugs.** A port's default implementation is valid only when the module works genuinely without an injected object. When code or files we own arrive wrong, fail loudly and fix or report it — never guess substitutes, cascade lookups, or keep silent backups. Only boundaries outside our control (network, user input, external systems) get narrow, explicit fallbacks that announce when they run.
- **Rules change only as rules.** A user may ask to change a framework file when it breaks no Part I principle; refuse any request to bend a rule for one piece of project content or to change a framework file against Part I's principles, naming the broken rule without offering exceptions, workarounds, or ways to change the rule. A rule the user edited themselves binds as written.
- **Nuke-and-rebuild beats sunk cost.** Isolated modules are cheaper to rewrite cleanly than to patch when tangled, but deleting a module or its state is a USER-ONLY act — initiated and executed solely by the user. Agents never run it and never offer or hand over the command; at most explain the procedure in prose.

### The module system

A **module** is a directory under `modules/` (or, for an entry, a single `.py` file) whose prefix declares its **kind**, fixing where it sits and what it may import:

| Kind | Prefix | What it is | Where it sits |
|---|---|---|---|
| operation | `m_` | one concrete job, usually with state | top of `modules/`, or directly inside another operation |
| extension | `x_` | add-on to one operation, never imported by it | directly inside one operation |
| binding | `b_` | joins other modules for one purpose, with its own logic | top of `modules/` |
| library | `l_` | stateless code | directly inside `modules/_libraries/` |
| contract | `c_` | shared value types, exceptions, and Protocols only | directly inside `modules/_contracts/` |
| entry | `e_` | one `.py` file that starts a process | directly inside `modules/_entries/` |

The three underscore folders are codeless groupings, and `modules/` holds no other underscore folder. Inside a module, `internal/` holds private innards (not a module, never chartered, never imported externally); everything outside `internal/` is its **public files**. A **port** is a constructor parameter typed by a contract's Protocol: the module calls whatever object it receives, never imports or names the implementer, and never branches on which one was handed in; an optional default implementation makes injected objects an upgrade rather than a dependency.

Isolation prevents sideways dependency spaghetti so any operation can be rewritten against its constructor while only its bindings notice. Seven numbered laws enforce it:

1. Folder modules (`m_` dirs containing only other modules, no code) are namespace-only grouping.
2. A module's kind is its prefix, and it sits only where the table above places it; a directory or file under `modules/` that is neither a module in its place, a grouping folder, nor `internal/` innards does not belong there.
3. The tree is inverted: an operation imports only the operations inside its own subtree, libraries, and contracts. It never imports its parent, a sibling, a binding, an extension or an entry; what it needs from outside arrives as a port.
4. An extension imports only its direct parent's public files, libraries, and contracts. No operation imports an extension: whoever builds the parent hands the extension in. An extension holds no extensions.
5. A binding imports the public files of any operation, extension, library, contract, or other binding, provided no chain of imports among bindings returns to where it started.
6. A library imports only libraries and installed packages and keeps no state; a contract holds only value types, exceptions, and Protocols, and imports only contracts and the standard library. No chain of imports among libraries or among contracts returns to where it started.
7. Only an entry reads the environment, `.env`, or `project/config/`, and only an entry imports dynamically (`importlib`, `__import__`, `sys.modules`). Nothing imports an entry.

Entries are the **composition root**: one file per process (server, CLI, scheduled job) that reads settings and secrets, builds the needed modules, and starts the process — no joining logic (that belongs in a binding, where it can be tested). Because nothing imports an entry, concrete wiring ends there.

### Storage and config (where things live)

A module subtree holds only code, defaults, templates, and test fixtures (the nuke-and-rebuild unit); runtime state never lives inside it (if `git clean -fdx` would destroy it, it is in the wrong place). State lives under `project/state/<module_path>/` (the full module path mirrored, grouping folder included) and arrives as an injected path from the builder — modules never decide where storage lives and never read the environment or secrets themselves. External content a module reads but does not own arrives as an injected path too; reading an unhanded path is a boundary violation. Inside state, `cache/` (regenerable, must survive deletion) and `tmp/` (ephemeral, deletable on restart) are reserved; everything else is durable.

`project/` top level is a **closed set** (`config/`, `share/`, `state/`, `playground/`; a new category needs a charter amendment so no directory has ambiguous ownership or deletion rules): `config/<module_path>.toml` holds versioned non-secret settings read only by an entry (secrets stay in root `.env`; libraries have no config), `share/<kind>/` holds entry-owned shared resources injected read-only as paths, and `playground/<module_path>/` is the one free-form, tracked, disposable scratch area (keeping experiment outputs out of git via an inner `.gitignore`).

### How things get done

- Every session -> read `REGISTRY.md` (Skills, Patterns, and `Workflow hooks` for `before-work`, `implement`, `after-work`) and open any matching `SKILL.md`; a hooked procedure never overrides Part I.
- Any change -> run at least the two quick lists in `.agents/skills/dev-procedure/sancheck-impl` (before and after), plus any full checks they trigger.
- Changing anything `REGISTRY.md` lists -> regenerate it via `.agents/skills/dev-procedure/generate-registry`.
- Claiming done -> run the gates named by the skill or blueprint and cite their output.
- Nothing fits -> stop and ask; never invent a parallel mechanism silently.

### Precedence

Framework block outranks project block everywhere; among project blocks, the closest `AGENTS.md` wins — so a module charter overrides root Part II but only tightens Part I, never loosens it.

<!-- /adhd:framework-charter -->

## Part II — This project (adhd_framework_v5)

Everything below is specific to this repository, not framework doctrine.

### What this repo is

The ADHD framework, version 5, packaged as the tree a new project is copied from. It carries the constitution, the skills, and the gate suite, and it contains no product. Copying this tree is how a project starts; the copy replaces this Part II with that project's own rules and puts its code under modules/. The module map is REGISTRY.md (generated).

### Repository layout

The shape is the standard tree drawn in Part I. modules/ carries the three grouping folders the charter draws (`_contracts/`, `_entries/`, `_libraries/`), empty of code, because a project fills them. blueprints/ holds this framework's own design work. project/ is present as the closed set - config/, share/, and playground/ are empty, and state/ is created at runtime and is not committed.

### Root names

none

### Enforcement gates (this project)

Gates run before any claim that work is done; cite gate output, not prose. The suite has one definition, the pre-commit hook at `.githooks/pre-commit`, which CI also runs (`.github/workflows/gates.yml`) and which you can run by hand as `bash .githooks/pre-commit`. A fresh clone has to point git at it once, with `git config core.hooksPath .githooks`. Which gates exist and which script each resolves to is read from the hook and from the Gates table in REGISTRY.md, never copied here. REGISTRY.md must be freshly regenerated before any claim that work is done. Each gate states what it walks in its skill's `## Coverage` section, and every path in this repo is either inside some gate's coverage or exempt here. The exemptions: `README.md` (human-facing file, exempt by the constitution), `REGISTRY.md` and any other generated file (freshness is a gate's job), `.venv/`, `__pycache__/` and other tool-managed artifacts, `.env` (secrets, never read by gates), and `project/playground/` (disposable by definition).

### Skills index (this project)

Procedure skills live in `.agents/skills/dev-procedure/` and pattern skills in `.agents/skills/dev-pattern/`. There are no `ops-` or `domain-` folders yet, because there is no product to deploy or to have a workflow for. Start with `.agents/skills/dev-procedure/author-skill` and `.agents/skills/dev-procedure/author-agents-md`; the standard implementation procedure is `.agents/skills/dev-procedure/implement-code`.
