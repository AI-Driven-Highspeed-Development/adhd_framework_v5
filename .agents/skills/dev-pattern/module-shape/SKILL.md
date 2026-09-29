---
name: module-shape
description: >
  What does a correct module look like on disk and at its edges? Use when
  creating, editing, splitting, moving or reviewing anything under modules/ -
  a new m_ directory, an import between modules, a ports.py, an internal/
  folder, a wire.py or other composition root, or a place the module writes
  files while it runs.
metadata:
  category: dev-pattern
  version: "2"
  requires: ""
  gates: verify_modules
  applies-to: "modules/**"
---

# Module shape

## When
Any work that touches a module's directory under `modules/`, at any depth: creating one, adding code to one, moving code between a module and its `internal/`, adding an import, wiring a module into a composition root, or deciding where the module's runtime files go. Creating a module has its own procedure, `create-module`, which requires this pattern; editing an existing one needs only this pattern. The laws the shape serves are stated once in the [root charter](../../../../AGENTS.md), Part I, sections The module system, Storage and config, and Naming. This pattern shows what following them looks like on disk and does not restate them.

## The way
A correct module, drawn from the gate's [legal fixture](assets/fixtures/legal/) plus the charter every real module carries:

```
modules/
└── m_agent/            # m_ prefix, a name that adds new information
    ├── AGENTS.md       # the module's charter
    ├── .gitignore      # optional: build output and caches written in this folder
    ├── ports.py        # public: contracts its children implement
    ├── facade.py       # public: what its parent calls
    ├── wire.py         # composition root, marked; nothing imports it
    ├── internal/       # private: imported by m_agent alone
    │   └── util.py
    └── m_memory/       # a child module, same shape, any depth
        └── store.py
```

Each part, and what makes it correct:

- **The directory** is `m_<name>` under the lowest ancestor that can host every conversation the module needs (laws 2 and 3), named by the charter's Naming section.
- **`AGENTS.md`** is the module's charter. Its ports and parent protocol are written there before any code exists to wire. Its sections are fixed by [charter-format](../charter-format/).
- **Top-level files are the public surface.** Everything a parent or a child needs from this module lives here, including the port types it hands its children:

```python
class MemoryPort:
    """Contract flowing down: children may import it, nobody must implement it."""
```

- **`internal/` is private** to the module holding it: its parent, its children and composition roots do not import it either. Anything a child needs moves up into a top-level file.
- **Imports reach only the module's own subtree and its ancestor chain**, spelled from `modules.` or relative. Everything else - a sibling, a stranger, whichever module finally answers a call - arrives as a handle the parent passes in when it builds the module (law 3).
- **The composition root that builds the module is a different kind of file**, the only one allowed to name concrete modules and read settings and secrets. Its shape is [composition-root-shape](../composition-root-shape/).

- **Nothing the running system writes lives in the subtree.** The module writes under the state path its parent hands it, `project/state/<module_path>/`; instance settings and any content authored elsewhere arrive as injected values or paths too (root charter, Storage and config).
- **Files a build or a tool writes into the subtree are ignored by the module's own `.gitignore`**, never by a line in the root file; where each ignore rule goes is [gitignore-format](../gitignore-format/).
- **A folder module holds only child modules and its charter** (law 6), and nothing sits loose directly under `modules/`.
- **The module's folders under `project/` carry its path.** Its state folder and its playground folder are `project/state/<module_path>/` and `project/playground/<module_path>/`, so renaming or deleting the module leaves a folder the gate reports; the top of `project/` holds only the four folders the root charter's Storage and config section names:

```
project/
├── config/m_agent.toml
├── share/fonts/
├── state/m_agent/m_memory/     # a child module's state, under its parent's
└── playground/m_agent/
    ├── .gitignore              # output the experiments write
    └── try_prompts.py          # anything not named m_ is the module's own content
```

## Smells
Caught by `verify_modules`, each as a FAIL line naming the file:

- `import-graph`: a module imports a sibling or a stranger. The fix is almost never the import - route the call through the lowest common ancestor and hand over a port, or absorb the child if the parent cannot run without it (law 5).
- `import-internal`: something outside a module imports its `internal/`. Move what the importer needs into a top-level file, or hand it over through a port.
- `import-root`: something imports a composition root.
- `import-loose`, `loose-file`: code sits directly under `modules/`, or a module imports such code. Move it into the `m_` directory that owns it; code several modules want is a common ancestor with a port, never a shared folder.
- `skill-module-import`: a skill script imports module code, or module code imports a skill ("framework files and runtime packs never import each other" - root charter, Operating discipline).
- `internal`: a charter inside `internal/`, which is innards and never a module.
- `root`: a name at the repository root that is not a framework name, not gitignored, and not a row in Part II's Root names table.
- `project-layout`: a folder or file at the top of `project/` other than `config/`, `share/`, `state/` and `playground/`.
- `project-mirror`: a folder under `project/playground/` named for a module that does not exist, or a file loose directly under it. The same finding under `project/state/` is a WARN: that folder is runtime data on one machine, and the user decides whether to delete it.

Review's job, because no script sees them:

- A parent that branches on which child exists (law 4).
- A parent that cannot run without its child (law 5) - no default implementation sits behind the port.
- A module reading a path it was not handed. Reading the environment or `.env` is failed by composition-root-shape's gate.
- Files the running system writes landing inside the subtree: `git clean -fdx` would destroy them.
- A parent passing an interface down to a child without using it itself - a sign the tree is deeper than the design needs, or a boundary sits in the wrong place.

## Related
- [composition-root-shape](../composition-root-shape/) - the file that builds modules and hands each its parent handle, state directory, settings and secrets.
- [gitignore-format](../gitignore-format/) - where a module's ignore rules are written; its gate fails a module's rule placed in the root `.gitignore`.

## Coverage
`verify_modules` walks:

- the `modules/` tree for shape: `m_` naming and `internal/` rules;
- every `.py` file under `.agents/skills/` and `modules/` for imports crossing between skills and modules;
- every `.py` file under `modules/` as a syntax tree for the import graph of laws 1 to 3, including imports of code in no `m_` directory and imports into another module's `internal/`;
- every file directly under `modules/` for loose code;
- the repository root's names against Part II's Root names table, without opening the files;
- the top of `project/`, and the folders under `project/state/` and `project/playground/`: the first level, then every `m_` folder below a mirrored one. Other names below the first level are the module's own content and are not walked. Files under `project/config/` are checked by composition-root-shape's gate.

What it deliberately leaves alone or treats specially:

- A pre-`m_` directory warns instead of failing, and is allowed only while an active blueprint tracks its rename.
- `from modules import m_x` is judged by the name it pulls out, the same as `import modules.m_x`. Code that puts one of its own folders on the import path and imports it by a bare name is not followed.
- Laws 4 and 5 are not visible in imports and stay review's job; law 6 is checked only at the top of `modules/`.
- Trees under `assets/fixtures/` hold deliberate violations, so the gate skips them when walking the real repo and checks them when pointed at one directly.
- `--emit-facts` prints the module list as JSON for `generate-registry`, which is the one place "what counts as a module" is decided.
- It does not read REGISTRY.md or any markdown other than the root charter's Root names table.

## DONE means
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- the diff shows none of the review-only Smells, and
- when the module tree changed, REGISTRY.md was regenerated by following `generate-registry`.
