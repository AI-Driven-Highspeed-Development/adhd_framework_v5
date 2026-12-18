---
name: module-shape
description: >
  What does a correct module look like on disk and at its edges? Use when
  creating, editing, splitting, moving or reviewing anything under modules/ -
  a new m_, x_, b_, l_ or c_ directory, a file in modules/_entries/, an import
  between modules, a Protocol in a contract, an internal/ folder, a Kept
  warnings note, or a place the module writes files while it runs.
metadata:
  category: dev-pattern
  version: "4"
  requires: ""
  gates: verify_modules
  applies-to: "modules/**"
---

# Module shape

## When
Any work that touches a module under `modules/`, at any depth: creating one, adding code to one, moving code between a module and its `internal/`, adding an import, joining modules in a binding, or deciding where the module's runtime files go. Creating a module has its own procedure, `create-module`, which requires this pattern; editing an existing one needs only this pattern. The kinds, their places and the laws on what each may import are stated once in the [root charter](../../../../AGENTS.md), Part I, sections The module system and Storage and config. This pattern shows what following them looks like on disk and fixes module naming.

## The way
A correct tree, drawn from the gate's [legal fixture](assets/fixtures/legal/) plus the charter every real module carries:

```
modules/
├── _contracts/
│   └── c_memory/
│       └── memory.py      # MemoryPort: a Protocol, nothing else
├── _entries/
│   └── e_agent.py         # reads the environment, builds b_assistant, starts it
├── _libraries/
│   ├── l_text/text.py     # imports l_words
│   └── l_words/words.py
├── b_assistant/
│   ├── AGENTS.md          # its charter, with a Kept warnings section
│   └── assistant.py       # builds m_agent, hands it x_log's hook
├── b_reports/reports.py
└── m_agent/
    ├── AGENTS.md
    ├── agent.py           # public: imports its child, l_text, c_memory, its internal/
    ├── internal/util.py   # private: imported by m_agent alone
    ├── m_memory/store.py  # a child operation, same shape, any depth
    └── x_log/log.py       # an extension: imports m_agent's public file; m_agent never imports it
```

Each part, and what makes it correct:

- **The directory's prefix is its kind,** and the kind fixes where it sits (module law 2): an operation at the top or inside an operation, an extension directly inside an operation, a binding at the top, a library, contract or entry directly in its grouping folder.
- **Naming:** module names use their kind's prefix and add only new information — no ancestor echo (`m_warehouse/m_stock`, never `m_warehouse/m_warehouse_stock`) and no filler suffixes (`_system`, `_core`, `_utils` name nothing). The prefix is not an echo of the grouping folder: `_libraries/l_dates` keeps its `l_`, so an import line, a log, or the registry says the kind without the path.
- **`AGENTS.md` is the module's charter,** for every kind except an entry, which is one file. Its sections are fixed by [charter-format](../charter-format/).
- **Files outside `internal/` are the public surface.** Everything another module may import lives there.
- **`internal/` is private** to the module holding it: its parent, its children, a binding and an entry do not import it either. Anything another module needs moves into a public file.
- **An operation's imports point down, never up or sideways** (module law 3): its own files, the operations inside its subtree, libraries and contracts, spelled from `modules.` or relative. Whatever it needs from elsewhere arrives as a port - a constructor parameter typed by a contract's Protocol:

```python
from modules._contracts.c_memory.memory import MemoryPort

class Agent:
    def __init__(self, hooks=(), name="", memory: MemoryPort | None = None):
        self.store = memory or Store()  # a default that keeps the agent correct without memory
```

- **An extension is handed in, never imported by its parent** (module law 4). Whoever builds the parent - a binding or an entry - passes the extension's callables to the parent's constructor; the parent calls them without knowing whose they are.
- **A binding joins modules and holds the logic of joining them** (module law 5): it may import any public file of an operation, extension, library, contract or other binding, so long as bindings never import each other in a circle.
- **A library and a contract import only their own kind** (module law 6): a library also imports installed packages and keeps no state; a contract imports the standard library and holds only value types, exceptions and Protocols.
- **Only an entry reads settings and secrets, and only an entry loads code by name** (module law 7). Its shape is [composition-root-shape](../composition-root-shape/).
- **Nothing the running system writes lives in the subtree.** The module writes under the state path it is handed, `project/state/<module_path>/`; instance settings and any content authored elsewhere arrive as values or paths it is handed too (root charter, Storage and config).
- **Files a build or a tool writes into the subtree are ignored by the module's own `.gitignore`**, never by a line in the root file; where each ignore rule goes is [gitignore-format](../gitignore-format/).
- **The module's folders under `project/` carry its whole path,** grouping folder included, so renaming or deleting the module leaves a folder the gate reports; the top of `project/` holds only the four folders the root charter's Storage and config section names:

```
project/
├── config/m_agent.toml
├── config/_entries/e_agent.toml   # a setting only the entry uses
├── share/fonts/
├── state/m_agent/m_memory/        # a child operation's state, under its parent's
└── playground/_libraries/l_text/
    ├── .gitignore                 # output the experiments write
    └── try_cleaning.py            # a name with no module prefix is the folder's own content
```

### Warnings that point at structure that ought to change

Two findings print as `WARN` and never fail, because the structure works but would be cleaner changed. The owner's word for them is 應當, "ought to".

- `should-flatten`: a binding imports another binding. Move what it uses into it, or both into the operation they serve.
- `should-become-parent`: a binding is the only importer of every operation it imports. As an operation holding them as children it would keep them out of every other binding's reach.

A binding that keeps the structure on purpose says so in its charter, and the warning stops printing:

```
## Kept warnings
- `should-flatten`: the report is shared with another binding, which would otherwise copy it.
```

## Smells
Caught by `verify_modules`, each as a FAIL line naming the file:

- `kind-place`: a module sits where its kind may not, a name under `modules/` has no kind's prefix, or `modules/` holds an underscore folder other than the three groupings.
- `loose-file`: code sits directly under `modules/` or in a grouping folder outside its kind (module law 1). `import-loose`: a module imports such code.
- `import-parent`: a child imports its parent or an ancestor. Take what it needs as a constructor argument typed by a contract.
- `import-extension`: an operation imports an extension - its own or another's. Hand the extension in from the binding or entry.
- `import-graph`: any other import a kind may not make - an operation importing a sibling or a binding, an extension importing an operation other than its parent, a library importing an operation. Two operations that must cooperate are joined by a binding above them, or one becomes the other's parent.
- `import-internal`: something outside a module imports its `internal/`. Move what the importer needs into a public file.
- `import-entry`: something imports an entry.
- `import-cycle`: libraries, contracts or bindings import each other in a circle.
- `contract-import`, `contract-content`: a contract imports outside the standard library and other contracts, or defines a function.
- `dynamic-import`: `importlib`, `__import__` or `sys.modules` outside an entry - an import the graph cannot see escapes every rule above.
- `skill-module-import`: a skill script imports module code, or module code imports a skill ("framework files and runtime packs never import each other" - root charter, Operating discipline).
- `internal`: a charter inside `internal/`, which is innards and never a module.
- `root`: a name at the repository root that is not a framework name, not gitignored, and not a row in Part II's Root names table.
- `project-layout`: a folder or file at the top of `project/` other than `config/`, `share/`, `state/` and `playground/`.
- `project-mirror`: a folder under `project/playground/` named for a module that does not exist, or a file loose directly under it. The same finding under `project/state/` is a WARN: that folder is runtime data on one machine, and the user decides whether to delete it.

Review's job, because no script sees them:

- A module branching on which object it was handed for a port - "if module X was handed in, do Y".
- A port with no default implementation where the module could run correct without it, or a default that hides a bug instead of running without the part.
- A hook of an extension that changes the outcome of its parent's call, runs before the parent's state is written, or swallows its own failure.
- A binding function that uses only one operation: the logic probably belongs in that operation.
- A binding keeping state that only one operation's code reads.
- A module reading a path it was not handed. Reading the environment or `.env` is failed by composition-root-shape's gate.
- Files the running system writes landing inside the subtree: `git clean -fdx` would destroy them.

## Related
- [composition-root-shape](../composition-root-shape/) - the entry that builds modules and hands each its state directory, settings and secrets.
- [gitignore-format](../gitignore-format/) - where a module's ignore rules are written; its gate fails a module's rule placed in the root `.gitignore`.

## Coverage
`verify_modules` walks:

- the `modules/` tree for kinds and places: each prefix where its kind may sit, the three grouping folders, and `internal/` rules;
- every `.py` file under `.agents/skills/` and `modules/` for imports crossing between skills and modules;
- every `.py` file under `modules/` as a syntax tree for the import graph of module laws 3 to 7, including imports of code in no module, imports into another module's `internal/`, dynamic imports, and what a contract defines;
- every file directly under `modules/` and the grouping folders for loose code;
- the repository root's names against Part II's Root names table, without opening the files;
- the top of `project/`, and the folders under `project/state/` and `project/playground/`: the first level, the grouping folders, then every module-prefixed folder below a mirrored one. Other names below are the module's own content and are not walked. Files under `project/config/` are checked by composition-root-shape's gate.

What it deliberately leaves alone or treats specially:

- `from modules import m_x` is judged by the name it pulls out, the same as `import modules.m_x`. Code that puts one of its own folders on the import path and imports it by a bare name is not followed.
- Branching on a port's object, a port's default and how hooks behave are not visible in imports and stay review's job; module law 1 is checked only at the top of `modules/` and in the grouping folders.
- The warnings read only a binding's own charter, and only the backticked codes under its `## Kept warnings` heading.
- Trees under `assets/fixtures/` hold deliberate violations, so the gate skips them when walking the real repo and checks them when pointed at one directly.
- `--emit-facts` prints the modules with their kinds, who imports whom and the warnings as JSON for `generate-registry`, which is the one place "what counts as a module" is decided.
- It does not read REGISTRY.md or any markdown other than the root charter's Root names table and bindings' Kept warnings sections.

## DONE means
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- every `WARN should-` line it prints was either acted on or kept with a reason in the binding's charter, and
- the diff shows none of the review-only Smells, and
- when the module tree changed, REGISTRY.md was regenerated by following `generate-registry`.
