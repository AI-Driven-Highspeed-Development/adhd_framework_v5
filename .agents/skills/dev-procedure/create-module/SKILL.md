---
name: create-module
description: >
  Use when adding a module to the tree under modules/, at any depth, or
  when deciding whether a new thing is a module at all. Walks the boundary
  test, asking first when nobody requested the module, naming and placing
  it, scaffolding it to the module shape, writing its charter, wiring it in
  a composition root, then regenerating REGISTRY.md and running the gates.
metadata:
  category: dev-procedure
  version: "3"
  requires: "module-shape, charter-format, composition-root-shape, author-agents-md, generate-registry"
  gates: "verify_modules,check_agents_md,generate_registry"
---

# Create a module

## When
Adding a module - a directory under `modules/` whose name starts with `m_`, at any depth - and the decision immediately before that: whether the thing in front of you is a module at all. What a finished module looks like is module-shape, which this procedure requires; the steps below are the order to get there and the decisions on the way. The laws themselves are stated once in the [root charter](../../../../AGENTS.md), Part I, section The module system.

## Steps
1. **Run the boundary test first: is this a module at all?** Law 5 asks: "can the parent run degraded-but-sane without it?" If the answer is No, stop this procedure: the functionality is internal structure, so absorb it into the parent, with private code under `internal/`. Promoting it anyway gives a parent that cannot function without its child. The deliberate way to turn a No into a Yes is to give the port a default implementation the parent can run on its own, so that "every child implementing that port becomes optional by construction" (root charter, Part I: The module system).
2. **Check the Patterns table in REGISTRY.md before designing.** module-shape always applies; conform to any other pattern that matches, citing its name. When nothing fits a need, record why each near-miss fails before inventing a way ("Never improvise a way silently" - root charter, Part I: Operating discipline).
3. **If nobody asked for this module, propose it and wait.** A request to add one is the permission. A module you decided on yourself mid-task goes to the user first - the boundary-test answer, what the port would be, and which parent would own it - because the human may want the capability absorbed into the parent instead, or placed under a different parent. This is the charter's "Ask before creating anything permanent."
4. **Name it** by the charter's Naming section. Choose carefully: renaming a module later means updating every charter, wiring file and blueprint that cites its path.
5. **Place it under the lowest ancestor that can host every conversation it needs.** Depth is free, so do not flatten the tree to make wiring feel easier; that is the coupling law 1 exists to prevent, arriving as a layout decision.
6. **Scaffold the directory to module-shape**, and write its `AGENTS.md` by following `author-agents-md`. Create `internal/` only when there is private code to put in it.
7. **Write the ports it offers and the parent protocol it needs into the charter before writing code.** The charter is what the code is then checked against, and a port designed after the code tends to mirror one caller instead of offering a generic capability (law 4).
8. **Wire it in a composition root**, shaped as composition-root-shape shows. Until an assembler builds the module and hands it its parent handle, its state path and its settings, nothing has been added to a running product.
9. **Regenerate REGISTRY.md, then run the gates and cite them.** Follow `generate-registry`, then run the gates this skill names and commit the regenerated REGISTRY.md with the module. The pre-commit hook runs the same suite.

## Edge cases
- **The boundary-test answer changes halfway through** - the parent turns out to need the child after all. Stop and absorb it; a module kept only because its directory already exists fails law 5 from then on.
- **A folder module that only groups other modules** is legal (law 6) and still carries a full charter, per charter-format.
- **The module turns out to be a mistake.** Deleting a module or its state is a "USER-ONLY act" (root charter, Part I: Operating discipline): explain the deletion procedure in prose and leave the command to the user. This skill creates modules; it never deletes them.

## DONE means
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- `python3 .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py .` exits 0 with the new charter counted and zero violations, and
- `python3 .agents/skills/dev-procedure/generate-registry/scripts/generate_registry.py . --check` exits 0, REGISTRY.md having been regenerated in the same commit as the module, and
- the diff shows none of module-shape's review-only Smells, and the wiring exists in a composition root.
