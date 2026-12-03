---
name: create-module
description: >
  Use when adding a module to the tree under modules/, of any kind and at any
  depth, or when deciding whether a new thing is a module at all and which
  kind it is. Walks the boundary test, picking the kind, asking first when
  nobody requested the module, naming and placing it, scaffolding it to the
  module shape, writing its charter, building it from a binding or an entry,
  then regenerating REGISTRY.md and running the gates.
metadata:
  category: dev-procedure
  version: "5"
  requires: "module-shape, charter-format, composition-root-shape, author-agents-md, generate-registry"
  gates: "verify_modules,check_agents_md,generate_registry, land_module"
---

# Create a module

## When
Adding a module - an operation, extension, binding, library or contract directory, or an entry file, under `modules/` - and the decision immediately before that: whether the thing in front of you is a module at all, and of which kind. What a finished module looks like is module-shape, which this procedure requires; the steps below are the order to get there and the decisions on the way. The kinds and the laws are stated once in the [root charter](../../../../AGENTS.md), Part I, section The module system.

## Steps
1. **Run the boundary test first: is this a module at all?** Ask whether the code that would use it stays correct without it - losing what it adds, but right in everything it still does. If not, stop this procedure: it is internal structure of that code, under its `internal/`. The deliberate way to turn a No into a Yes is to give the port a default implementation the user can run on alone, so that anything handed in for the port is an upgrade rather than a dependency.
2. **Pick the kind by what the code is, not by where it is convenient:**
   - it keeps no state and could serve any product → a library;
   - it is only types, exceptions and Protocols several modules must agree on → a contract;
   - it adds behaviour to one operation, which runs correct without it → an extension of that operation;
   - it joins two or more modules for one purpose, with logic of its own → a binding;
   - it reads settings and secrets and starts a process → an entry, holding nothing beyond that;
   - otherwise it does one concrete job → an operation, at the top of `modules/` or inside the one operation that alone uses it.
3. **Check the Patterns table in REGISTRY.md before designing.** module-shape always applies; conform to any other pattern that matches, citing its name. When nothing fits a need, record why each near-miss fails before inventing a way ("Never improvise a way silently" - root charter, Part I: Operating discipline).
4. **If nobody asked for this module, propose it and wait.** A request to add one is the permission. A module you decided on yourself mid-task goes to the user first - the boundary-test answer, the kind and why, and what would build it - because the human may want the capability absorbed instead, or given another kind. This is the charter's "Ask before creating anything permanent."
5. **Name it** by the charter's Naming section, with its kind's prefix. Choose carefully: renaming a module later means updating every import, charter, config file and blueprint that cites its path, and moving its folders under `project/`.
6. **Place it where its kind may sit** (module law 7). An operation goes inside another operation only when that operation is the only one that will ever use it; otherwise it sits at the top and a binding joins it to the rest.
7. **Scaffold it to module-shape**, and write its `AGENTS.md` by following `author-agents-md` - every kind but an entry has one. Create `internal/` only when there is private code to put in it.
8. **Write the ports it takes, the Protocols it satisfies and the hooks it accepts into the charter before writing code.** The charter is what the code is then checked against, and a port designed after the code tends to mirror one caller instead of offering a generic capability. A Protocol two modules must share goes into a contract, never into either of them.
9. **Build it where it is used.** An operation inside another is built by that parent; anything else is built by a binding or an entry, shaped as composition-root-shape shows. Until something builds the module and hands it its state path and settings, nothing has been added to a running product.
10. **A module that already exists in another repository is landed, not rewritten.** When the owner wants a module from a checkout of a repository they control, run `python3 .agents/skills/dev-procedure/create-module/scripts/land_module.py . land --from <source checkout> <module path>`, naming with `--wire` every module outside the subtree that its code imports (and passing `--update` to upgrade an already-landed module in lockstep). The tool copies or updates the subtree and the skills bound to it (non-`dev-*` procedures and patterns bound via `metadata.module` or `applies-to`, plus their non-`dev-*` requirements), writes the entry in `adhd.lock` whose shape is [module-exchange](../../dev-pattern/module-exchange), and syncs the hook lines with their source arguments; nothing is written unless every check passes.
11. **Regenerate REGISTRY.md, then run the gates and cite them.** Follow `generate-registry`, then run the gates this skill names and commit the regenerated REGISTRY.md with the module. The pre-commit hook runs the same suite.

## Edge cases
- **The boundary-test answer changes halfway through** - the user of the module turns out to need it after all. Stop and absorb it; a module kept only because its directory already exists is internal structure wearing a module's name.
- **Two operations turn out to need each other.** Neither imports the other (module law 8): either a binding joins them, or one becomes the other's parent because it alone uses it.
- **A folder module that only groups other modules** is legal (module law 6) and still carries a full charter, per charter-format.
- **The module turns out to be a mistake.** Deleting a module or its state is a "USER-ONLY act" (root charter, Part I: Operating discipline): explain the deletion procedure in prose and leave the command to the user. `land_module.py` includes an `unland` subcommand for the user to remove a landed module together with its unshared skills, hook lines and lockfile entry; an agent never runs it or hands over a ready-to-paste command. This skill creates and updates modules; it never deletes them.

- **The source is not a checkout the owner controls.** A hosted release from another publisher needs its signature checked, and that is not built: the tool refuses an entry that names a key. Ask the owner before landing anything that is not a local checkout.

## DONE means

- `python3 .agents/skills/dev-procedure/create-module/scripts/land_module.py . --check` exits 0, and
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- `python3 .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py .` exits 0 with the new charter counted and zero violations, and
- `python3 .agents/skills/dev-procedure/generate-registry/scripts/generate_registry.py . --check` exits 0, REGISTRY.md having been regenerated in the same commit as the module, and
- the diff shows none of module-shape's review-only Smells, and something builds the module.
