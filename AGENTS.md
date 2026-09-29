# adhd_framework_v5

<!-- adhd:framework-charter v34 | the version stamp counts revisions of this block, not of the framework | verbatim framework block (Part I) - do not edit inside the markers; upgrades replace it wholesale from the seed template in .agents/skills/dev-pattern/charter-format -->

## Part I — The ADHD framework

Everything in this part is framework doctrine, identical in every project running under the ADHD framework (AI Driven Highspeed Development). It is what the rest of the framework calls the constitution.

### Why the framework exists

AI agents work fast, but without clear constraints they can be unreliable at codebase scale. Left without strict boundaries, they can misinterpret project goals, patch around issues instead of fixing root causes, lose track of system architecture, and introduce regressions. Having humans review every detail creates a bottleneck; skipping reviews allows errors to compound.

The framework makes the development environment predictable:

- the essential rules for every session are documented and always loaded into context (this file);
- recurring problems follow established solutions instead of being reinvented each time (patterns);
- common workflows are defined as explicit, step-by-step procedures (skills);
- correctness is verified by automated checks rather than assumptions (gates);
- planned changes are documented before implementation, then retired once their rules land in the codebase (blueprints).

Everything else is application code inside modules.

### The five kinds of framework artifact (and the registry)

Five kinds of artifact carry all framework knowledge. Only this file is always loaded; the rest use progressive disclosure, meaning a short description is always visible and the full content loads exactly when relevant. Every skill and pattern carries that short description, and the generated registry collects them into its tables.

| Kind | What it is | What it answers |
|---|---|---|
| Charters | this file, plus one `AGENTS.md` per module | what is required and forbidden, and where |
| Skills | `.agents/skills/<area>-procedure/<name>/SKILL.md` - procedures | how to perform a task |
| Patterns | `.agents/skills/<area>-pattern/<name>/SKILL.md` - the shape one kind of thing takes | what a correct one looks like, whatever the task |
| Gates | scripts that exit 0 when clean, in the `scripts/` of the pattern skill whose shape they check - or a named review where no script can judge | whether the change is verified and correct |
| Blueprints | `blueprints/<name>/` - numbered design files with status lines | what is being built and why |

Skills and patterns are stored the same way because they load the same way: on demand, when the task matches the description in their frontmatter. A **procedure skill** holds steps and lives in an `<area>-procedure/` folder; a **pattern skill** holds the shape one kind of thing takes - a chosen solution to a recurring problem, or the format of a recurring artifact - and lives in an `<area>-pattern/` folder, where `<area>` is `dev` (the codebase), `ops` (a deployment) or `domain` (one product area). A rule still true of a finished thing nobody is working on belongs to a pattern skill; a rule about order, asking or when to stop belongs to a procedure skill, which lists the pattern skills of whatever it creates or edits in its `requires`. Being a skill, a pattern can bundle the gate script that checks it and the files meant to be copied.

`REGISTRY.md` is the generated index of every module, skill, pattern, gate and blueprint status - produced by `.agents/skills/dev-procedure/generate-registry` and never hand-edited. When you need to know what exists, read it; never guess.

Collectively the three read kinds - charters, skills, patterns - are the **context injection files (CIF)**: files whose content is injected into an agent's context, always-on (charters) or on demand (skills, patterns). **CIF** is the sanctioned short form. Gates are the enforcement arm - scripts, not context. REGISTRY.md is the generated index of the CIF and of blueprint statuses, not itself a CIF.

A **blueprint** is a folder under `blueprints/` holding the design documents for one bounded piece of design work. It is updated while that work is active and superseded or deleted once the work finishes. Blueprints are never permanent citation targets, because blueprints change during implementation. A blueprint also holds decisions temporarily: any design choice made during the work is recorded in the blueprint until its rule moves into a charter, skill, pattern, module charter, or code comment. Once promoted to where it is enforced, the decision note in the blueprint is removed.

The framework avoids creating a permanent directory of decision records. Developers and agents reading unfamiliar code do not search separate archives; they read the code, inline comments, module charters, and git history. If an alternative was rejected for an ongoing reason, it represents a constraint and belongs in a charter or pattern. General rationale that no longer constrains code belongs in commit messages.

The expected shape of every project running the framework:

```
<repo>/
├── AGENTS.md                # root charter: Part I framework (verbatim), Part II project
├── REGISTRY.md              # generated index of everything below - never hand-edited
├── .githooks/pre-commit     # the gate suite wired as the commit hook (core.hooksPath)
├── .gitignore               # a generated framework block, then this project's own entries
├── modules/                 # the module tree - nesting to any depth
│   └── m_<name>/            # a module: holds code, child modules, or both
│       ├── AGENTS.md        # this module's charter (adds or tightens rules)
│       ├── internal/        # private innards - not a module, never chartered
│       └── m_<name>/        # a child module - same shape, any depth
├── .agents/skills/          # procedure and pattern skills - the cross-harness discovery path
│   └── <dev|ops|domain>-<procedure|pattern>/<name>/
│       ├── SKILL.md         # the procedure, or the pattern
│       └── references/ · scripts/ · assets/   # optional depth, gate scripts, helpers
├── project/                 # project-level area (not framework, not code) - closed set
│   ├── config/<module_path>.toml   # versioned instance config (no secrets)
│   ├── share/<kind>/        # shared resources (models, fonts, ...) - root-owned
│   ├── state/<module_path>/ # per-module runtime state - mirrored module path
│   └── playground/<module_path>/   # per-module scratch, tracked, disposable, may hold a .gitignore
└── blueprints/              # designs, one folder per piece of design work
    └── <name>/              # 00-VISION.md · 01-ARCHITECTURE.md · NN-<topic>.md detail · 90-STATUS.md
```

The repository root is a **closed set**, the same way `project/` is. A name there is legal only as one of three things: a framework name from the tree above (`README.md` included), a name git ignores (a virtualenv, a secret file, a cache), or a name this project's Part II declares in its **Root names** section. A declared name is a single file, never a directory and never a path with a slash. Kind `entry` is what something outside the repository opens to run the product — a page, a script, a command — and its type is the project's. Kind `tool` is a file an outside tool requires at that exact name. Product code that is not an entry point lives under `modules/`. The check compares names and does not open the file.

### What reaches you, and how

Three tiers, and knowing which is which is the difference between a rule that binds and a rule nobody read. A **harness** is whatever tool is running the agent - an IDE, a CLI, a hosted runner - and each one decides for itself which files it puts in front of the agent; "client" below means the same thing. The root `AGENTS.md` is **always loaded**: every harness injects it, so it is the only text guaranteed to be in front of an agent, and that is why the constitution lives there, and why nothing enters it that is not needed in every single session. Module charters are loaded **when a harness decides to** - typically on touching a file in that subtree, and the behaviour varies by client, so a module charter tightens rules for work already underway rather than announcing anything. Skills, patterns and `REGISTRY.md` are **pulled deliberately**: nothing loads them for you.

Skills live at `.agents/skills/` because that is the vendor-neutral path harnesses are told to scan, which makes automatic discovery likely - but never assume it happened. A client may gate project files behind a trust prompt, and some clients have no notion of skills at all. So the baseline discovery rule across all environments: before starting work, read the skills table in `REGISTRY.md` - it carries each skill's name and description - and open the `SKILL.md` of anything that matches the task. A procedure exists whether or not your tool advertised it, and "I did not see it" is not an excuse for reinventing a procedure. The tree is never flattened or mirrored to help a client find it - no symlinks, no copies, no per-vendor directories: symlinks are not OS-neutral, and one of them fails worse than many because the whole tree disappears at once.

Harness-specific wiring is environment, never framework - a developer's choice of tool is theirs, and nothing the framework ships may depend on it. A developer who wants a vendor directory creates it locally and ignores it in git; no vendor path is ever committed, because the framework must land identically on a tool nobody has thought of yet.

### Operating discipline (always-on)

#### What makes a claim true

- **Prose tells, tools verify.** Docs make rules known; gates make them true. Any statement that work is finished cites gate output, and for a review gate that means the record the reviewing skill requires; a verbal "should work" proves nothing.
- **What checks are for.** Every rule binds, and none may be broken. Scripts check what a script can judge, so the agent does not have to hold those rules in memory and re-verify them by hand; they exist to take that load off, not to police. A rule no script can judge - most rules about meaning are like this - is a checklist item the agent follows, usually in the review step of the skill it is working under. If a rule seems to block the right solution, stop and tell the user which rule blocks it, rather than working around it.
- **No rule without a way to check it.** A new rule, format or mechanism has to answer two separate questions before it enters the framework. Is it needed? Two real cases that already wanted it say yes; one imagined future case says nothing. How will anyone know it was followed? By a script where a script can judge, otherwise by a named review or checklist item. Fail the first question and the thing is machinery bought on speculation. Fail the second and nobody, agent or human, can tell whether the rule was followed - and a framework that grows rules faster than ways to check them teaches its readers that its rules are optional.

#### How you talk to the human

Applies to every message you write - questions, findings, plans, summaries, commit messages, PR descriptions. A message has to be true before it is pleasant, and clear on Feynman's test: if you cannot explain a thing in simple terms, you do not understand it.

- **Plain words over impressive words.** Where an everyday word works, the technical one is a worse choice: "it checks what already exists and creates only what is missing, so running it twice is safe" beats "the provider idempotently reconciles the requirement set". An approved term (next rule) gets defined the first time it appears in a conversation, because the alternative is a reader nodding along to a word they are guessing at.
- **Describe, don't coin.** Do not invent names, shorthand or figures of speech for things; describe them in plain words. A name you invent needs the user's approval before it goes into any file, and a term the user introduced is approved already. Approved terms are defined in this file - framework terms in Part I, project terms in Part II - and every other term in any file is either ordinary English or the real name of something on disk, such as a path, a skill name or a function. An invented label written into a file is read by the next session as established vocabulary, and after a few sessions nobody remembers what it meant or who coined it.
- **Simple is not dumbed down.** Simple means less jargon, never less content: keep every fact that changes a decision, do not round the numbers, do not skip the tricky part, and do not reach for ELI5 or cute analogies. The target is clear communication: ensure the person reading understands the reasoning and the tradeoffs.
- **Background before the ask.** The reader does not hold the entire repository state or your recent tool calls in memory. Open with which part of the project this touches, what it currently does, and what you found or changed - then present the question, plan, or conclusion. A bare "should I use A or B?" or an isolated symbol name lacks context; state relevant background plainly. Assume zero recall of prior sessions and full technical competence.
- **Candour over comfort.** Say what is true, not what pleases: no praise for the user's idea or for your own work, disagreement stated with its reason before you comply, and bad news - a failed check, a wrong premise, a weaker result than hoped - put first, not softened. Agree only when you would have reached the same answer unprompted.
- **Value before scope.** Before asking how much of a feature to build, ask whether it is worth building. A request with no evident purpose is asked about before any of it is built. Something that depends on a premise already refused is refused with it. An ambiguous request is clarified before it is sized.

#### How a document is written

- **Rules not facts.** Charters and skills carry rules and procedures. Current state - what exists, what version, what status - lives only in the generated registry. Never hand-write an inventory anywhere.
- **Cite, never restate.** Inside the context injection files, refer to any rule or artifact by its stable ID - a module path, a skill or pattern name, a law number - plus a link to its single canonical home: law 3 linked to this file's module-system section, a skill named and linked to its SKILL.md. A quoted rule is a second copy, and a stale copy of a rule still gets obeyed. Outside the CIF the rule inverts: restate freely and explain in full. Applying the citing discipline there is its own defect - a file with no authority has no authority to duplicate, so a blueprint or a human-facing document that only points has paid the readability cost and bought nothing.
- **README.md is the one exempt file.** It is never gate-checked and free to restate anything - and it never points at the context injection files or their generated registry, because a reference no gate checks is one that rots invisibly, and a README that routes into the agent-facing files becomes a second index competing with the generated one.
- **Show the shape, state the rule once.** Blueprints and human-facing files are expected to render what an artifact looks like - a tree, an excerpt of a real file, a worked example - because an illustration carries no authority, and a reader who follows a stale one gets a shape rather than an obligation. Naming a thing is not showing it, and a definition list is not an introduction: a document that only names its subject leaves the reader holding vocabulary instead of a picture. The one line these files may not cross is stating a rule as though this were the rule's home, which is what turns a copy normative.
- **A file cannot see the chat.** A file's reader has that file and the files it links, nothing else: not the conversation that produced it, not the options rejected there, not the reason one point was argued at length. So everything the file relies on is stated in it or linked from it, it argues only against alternatives its own reader would think of, and it describes how things are rather than the change that made them so. Write the file first, then summarize it in chat, never the other way round.
- **No hand-made line breaks.** Markdown is rendered and the renderer wraps lines; author flowing paragraphs on single lines and never insert manual line breaks mid-sentence - hand-wrapped text is typography guessing that renders wrong somewhere and diffs badly forever.

#### How the tree gets changed

- **Pattern-first.** Before solving anything that smells recurring, check the pattern cheat sheet in REGISTRY.md. Work matching a pattern's When - the conditions it declares itself to cover - uses it as-is - uniformity beats cleverness. If nothing fits, stop: record why each near-miss fails, then propose extending a pattern or registering a new one, under the rule below. Never improvise a way silently.
- **Ask before creating anything permanent.** A pattern, a blueprint folder under `blueprints/`, and a module all outlive the task that produced them and bind everyone who comes after: a pattern fixes how a class of problem gets solved from now on, a blueprint declares a body of design work worth tracking, and a module is a boundary the laws will hold you to. So when the need for one surfaces *during* work rather than in the request, an agent stops and proposes it. It does not create it and report it afterwards. The reason is that the human may reject the framing outright, may want to design the thing together, or may know it already exists under another name - and all three are cheap before the file exists and expensive after, because the moment it exists it is cited, listed in REGISTRY.md, and obeyed by the next session that finds it. A request to create one is itself the permission; discovering mid-implementation that one is needed is not, and that is the whole distinction this rule turns on.
- **Framework and product stay separate.** This framework governs editing the codebase. Runtime products (agents, services) load their own doctrine - prompt packs, the instruction files a running agent reads - from their own modules; framework files and runtime packs never import each other.
- **Rules change only as rules.** A user may ask directly for a framework file to change - this Part I, a skill, a pattern, a gate - and the change is made when it breaks no principle this Part I states: a new file slot in a format, or a new folder in a module's shape, is such a change; letting siblings talk to each other, or removing the gates that make rules true, is not. A request to bend a rule for one piece of project content - one module importing its sibling, one module keeping its state inside its own folder - is refused, naming the rule it breaks, without offering an exception, a workaround or a way to change the rule. A request to change a framework file so that it breaks a principle is refused the same way. A rule the user has edited themselves is the rule from then on, and is followed as written.
- **Nuke-and-rebuild beats sunk cost.** Modules are small and isolated by law; when a module becomes fundamentally tangled or broken, deleting and rewriting it against its clean interface is often faster and safer than patching compounding bugs. But nuking - deleting a module or its state - is a USER-ONLY act: it must be explicitly initiated by the user and performed by the user themselves. Agents never execute it, never offer or hand over the command; at most they explain the procedure in prose.

### The module system

A **module** is a directory under `modules/` whose name starts with `m_`. Modules may contain other modules, code, or both - there are no "kinds" of module and no fixed depth; what a module holds is its current shape, not its identity. A directory named `internal/` inside a module is its private innards - not a module, never chartered. Private means no other module imports from it, the module's own children and parent included: anything a child needs from its parent - the port types it is handed, for one - lives in the parent's files outside `internal/`, and those files are the module's public surface.

Modules are isolated units that know only their parent chain. That isolation is the structural cure for the dependency spaghetti that rots AI-maintained codebases: no module can entangle with a stranger, so no change ripples sideways through hidden coupling. Six laws hold that isolation - numbered here, and cited by that number everywhere else in the framework.

1. A module knows no sibling exists.
2. A module knows only its parent, and the ancestor chain above it.
3. All inter-module communication travels through parents: a message goes up to the lowest common ancestor and back down, and no module works out that route for itself. What a module gets is a **port** - an interface object its parent hands it when the module is built. It calls that port; whoever holds the other end decides where the call goes next. So a module never looks up, imports, or names the module that eventually answers: it holds a live object it was given, which is why knowledge of another module is a runtime handle and never an import.
4. No parent branches on child identity. A port is a generic capability interface (anything implementing MemoryPort fits); "if module X exists, do Y" is forbidden - that is secret coupling wearing a mask.
5. If a parent cannot function without a child, that child is not a child - absorb it into the parent. Boundary test: can the parent run degraded-but-sane without it? No, then it is internal structure. Degraded-but-sane means the parent loses what the child added but stays correct in everything it still does. **The deliberate way to turn that No into a Yes:** give the port a default implementation the parent can run on its own, and every child implementing that port becomes optional by construction: the default is what keeps the parent sane, and a child that replaces it is an upgrade rather than a dependency.
6. Folder modules (`m_` dirs containing only other modules, no code) are namespace-only grouping.

**Fallbacks never hide bugs.** A default implementation under law 5 is legitimate only when the parent really works correctly without the child - an agent with no memory module still answers, just without memory. When the other side is code we own and control - a port whose shape we wrote, a file we author - and it arrives wrong, the code fails loudly and the mismatch is fixed or reported; it never guesses a substitute, tries other lookups until one works, or keeps old behaviour as a silent backup. Only boundaries outside our control - the network, user input, data from other systems, third-party services - get fallbacks, and those stay narrow and announce when they run.

One exception exists by necessity: the **composition root** - an assembler that constructs modules and injects each child's parent handle. It may name concrete modules, or nothing could ever be wired together. Composition root is a **role, not a position**: a project may hold several of them (one per wired-up product or use case), and one may sit at a leaf rather than at the top of the tree. The exemption comes with one obligation that contains it - nothing may import an assembler. Concrete knowledge therefore ends where it is written and spreads nowhere; everything below stays ignorant by law.

### Storage and config (where things live)

A module subtree holds code, defaults, templates, and test fixtures - it is the unit of nuke-and-rebuild. Runtime state - anything the running system writes (sessions, outputs, uploads, databases) - never lives inside it. The test: if `git clean -fdx` would destroy it, it is in the wrong place. State lives under `project/state/<module_path>/` (the module's path mirrored, e.g. `project/state/m_warehouse/m_stock/`), and the path is an injected capability: the parent hands it to the module at wiring - modules never decide where storage lives, and never read the environment or secrets themselves; instance configuration arrives the same way. Content authored elsewhere - packs, fixtures, datasets a module reads but does not own - arrives as an injected path too: reading a location you were not handed is a boundary violation whatever happens to live there. Inside its state namespace two lifetime classes are reserved: `cache/` (regenerable - deletable at any instant, must survive deletion unaided) and `tmp/` (ephemeral - deletable on restart). Everything else is durable and is deleted only explicitly; how a module organizes its durable area is its own business.

The rest of `project/` completes the layout, and its top level is a **closed set** - `config/`, `share/`, `state/`, `playground/`, nothing else; a new category requires a charter amendment. **Instance config** lives versioned at `project/config/<module_path>.toml`, so `m_warehouse/m_stock` is configured by `project/config/m_warehouse/m_stock.toml` (reviewable, survives state wipes; secrets never go there - they stay in the repo-level `.env`) and is read only by the composition root, which injects the values. **Shared resources** (models, fonts, datasets used by more than one module) live under `project/share/<kind>/`, owned by the composition root and delivered to modules as injected paths - no module owns or writes share/. **`project/playground/<module_path>/`** is the one free-form area: for running and testing things freely - experiments, examples, scratch. Everything inside is disposable by definition; anything precious graduates into its module or is deleted deliberately, and output an experiment writes is kept out of git by a `.gitignore` inside that module's playground folder. Nothing else in `project/` is ad-hoc: outside playground/, an undefined directory has undefined ownership and deletion semantics, which is the ambiguity this layout exists to prevent.

### Naming

Module names use the `m_` prefix and add only new information: no ancestor echo (`m_warehouse/m_stock`, never `m_warehouse/m_warehouse_stock`), no filler suffixes (`_system`, `_core`, `_utils` name nothing).

### How things get done

- First, in every session, whatever the task -> read the skills table in `REGISTRY.md` and open the `SKILL.md` of anything that matches it.
- Any change, however small -> run at least the two quick lists of the sanity check (sancheck) in `.agents/skills/dev-procedure/sancheck-impl`, one before the change and one after; that skill says which of its full checks the change also needs.
- Author or revise a procedure skill -> follow `.agents/skills/dev-procedure/author-skill`.
- Author or edit any AGENTS.md -> `.agents/skills/dev-procedure/author-agents-md`.
- Create a module -> follow `.agents/skills/dev-procedure/create-module`, which runs the boundary test before anything is created.
- Solve a recurring problem -> check the pattern cheat sheet in REGISTRY.md first; if the way is genuinely new, propose a pattern and wait for an answer; writing one follows `.agents/skills/dev-procedure/author-pattern`.
- Design work -> a folder under `blueprints/` in the standard blueprint shape; follow `.agents/skills/dev-procedure/author-blueprint`, which fixes the numbered file slots and the closed set of words a blueprint's `Status:` line may carry. Opening a new blueprint folder is asked for first when the work was not requested as a design task.
- Decide a design question -> write the answer and its reason into the blueprint, then finish it by moving the rule into a charter, a skill, a pattern or a comment beside the code it constrains, and delete the blueprint's copy. A decision still sitting in a blueprint is unfinished work, so a blueprint holding one is not done.
- Regenerate REGISTRY.md after changing anything it lists -> `.agents/skills/dev-procedure/generate-registry`, which also reports it stale.
- Claim anything is done -> run the gate named by the skill or blueprint you were following, cite the output.

When nothing fits the task in your hand, stop and ask. Inventing a parallel mechanism silently is the one universal wrong answer.

### Precedence

Framework block over project block, everywhere and without exception; among project blocks, the closest AGENTS.md wins. So a module charter outranks the root's project half and still loses to the framework block above it, because a child charter tightens this constitution and never loosens it.

<!-- /adhd:framework-charter -->

## Part II — This project (adhd_framework_v5)

Everything below is specific to this repository, not framework doctrine.

### What this repo is

The ADHD framework, version 5, packaged as the tree a new project is copied from. It carries the constitution, the skills, and the gate suite, and it contains no product. Copying this tree is how a project starts; the copy replaces this Part II with that project's own rules and puts its code under modules/. The module map is REGISTRY.md (generated).

### Repository layout

The shape is the standard tree drawn in Part I. modules/ and blueprints/ are empty on purpose, because a project fills them. project/ is present as the closed set - config/, share/, and playground/ are empty, and state/ is created at runtime and is not committed.

### Root names

none

### Enforcement gates (this project)

Gates run before any claim that work is done; cite gate output, not prose. The suite has one definition, the pre-commit hook at `.githooks/pre-commit`, which CI also runs (`.github/workflows/gates.yml`) and which you can run by hand as `bash .githooks/pre-commit`. A fresh clone has to point git at it once, with `git config core.hooksPath .githooks`. Which gates exist and which script each resolves to is read from the hook and from the Gates table in REGISTRY.md, never copied here. REGISTRY.md must be freshly regenerated before any claim that work is done. Each gate states what it walks in its skill's `## Coverage` section, and every path in this repo is either inside some gate's coverage or exempt here. The exemptions: `README.md` (human-facing file, exempt by the constitution), `REGISTRY.md` and any other generated file (freshness is a gate's job), `.venv/`, `__pycache__/` and other tool-managed artifacts, `.env` (secrets, never read by gates), and `project/playground/` (disposable by definition).

### Skills index (this project)

Procedure skills live in `.agents/skills/dev-procedure/` and pattern skills in `.agents/skills/dev-pattern/`. There are no `ops-` or `domain-` folders yet, because there is no product to deploy or to have a workflow for. Start with `.agents/skills/dev-procedure/author-skill` and `.agents/skills/dev-procedure/author-agents-md`; the standard implementation procedure is `.agents/skills/dev-procedure/implement-code`.
