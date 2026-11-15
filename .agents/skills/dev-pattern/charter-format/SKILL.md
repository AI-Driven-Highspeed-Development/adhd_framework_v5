---
name: charter-format
description: >
  What does a correct charter look like, at the repository root and in a
  module? Use when creating, editing or reviewing any AGENTS.md -
  the root constitution with its verbatim framework block and project part,
  or a module charter at any depth under modules/ - including its sections,
  its length, and what it may never contain.
metadata:
  category: dev-pattern
  version: "2"
  requires: ""
  gates: check_agents_md
  applies-to: "AGENTS.md, modules/**/AGENTS.md"
---

# Charter format

## When
Any work on an `AGENTS.md`: writing one for a new module, editing a rule in one, upgrading the framework block in the root charter, or reviewing a diff that touches either kind. AGENTS.md is a cross-tool standard that coding agents read automatically as instructions for the subtree it sits in; this repo calls each one a **charter**. The procedure for writing one is `author-agents-md`, which requires this pattern. The section tables are [references/charter-sections.md](references/charter-sections.md).

## The way
Two kinds, told apart by path alone - no frontmatter says which:

```
AGENTS.md                       # root charter: Part I verbatim, Part II project
modules/m_agent/
├── AGENTS.md                   # module charter
└── m_memory/
    └── AGENTS.md               # a child module's charter, the same shape at any depth
modules/_libraries/l_text/AGENTS.md   # every kind but an entry has one, in the same shape
```

- **The root charter is composed.** Part I is the framework block, copied verbatim from [assets/framework-charter.md.tmpl](assets/framework-charter.md.tmpl) between the `adhd:framework-charter` markers, with the template's version in the opening marker. Part II is this project's own rules under fixed `###` headings, and it may only tighten Part I. Scaffold: [assets/root.md.tmpl](assets/root.md.tmpl).
- **A module charter has six fixed sections, in order, every one present, whatever the module's kind.** A section that does not apply says so rather than disappearing, so every charter has a shape a reader knows before reading. Scaffold: [assets/module.md.tmpl](assets/module.md.tmpl). Part of one filled in, for the `m_agent` module drawn above:

```markdown
# m_agent

## Purpose
Answers a user's question with a language model, recalling earlier turns when it is handed a memory.

## Ports
MemoryPort from the memory contract - anything that stores and recalls past turns. Without one the agent still answers, forgetting between turns.
```

- **A binding may add a seventh section, `## Kept warnings`,** after Local rules: one bullet per warning the module gate prints for it and the owner chose to keep, naming the backticked code and the reason. The gate stops printing a warning listed there.

- **Prose and rules only.** No frontmatter, no machine-readable blocks, no inventory - no lists of children, versions or counts, which the generated REGISTRY.md holds. The one list a root charter holds is its `### Root names` table, because the tree gate has nothing else to compare the root directory against.
- **Other modules go unnamed.** A charter describes its ports as capabilities ("anything implementing MemoryPort"), never as a particular module. Who imports whom is a fact REGISTRY.md generates from the code, and a module named in prose goes stale without anyone noticing when that module is renamed or removed.
- **Length is not capped.** Past 4000 characters a module charter draws a warning asking whether the length is worth paying on every touch of its subtree; depth that is not a rule moves to a skill reference or a docstring.

## Smells
Caught by `check_agents_md`:

- A charter missing a required section for its kind.
- Frontmatter in a charter.
- A charter naming another module's directory.
- A root charter without the framework block, or with a block that differs from the seed - edited inside the markers, or left at an old version.
- A template placeholder, such as `__MODULE_NAME__`, left outside code in a charter made from a scaffold.
- `WARN weight`: a module charter past 4000 characters. It never fails a commit; it asks the question above.

Review's job:

- A child charter that loosens a root rule instead of tightening it - the closest charter wins only among project rules, never over Part I.
- A capability described so narrowly that only one module could fill it, without naming it.
- An inventory written as prose - "the three children are..." - that the name check cannot see.
- An exception granted in one charter that should have been a deliberate change to the root charter.

## Related
- [module-shape](../module-shape/) - the module around the charter; its public surface and ports are written in the charter's sections, and its Kept warnings silence the gate's warnings.

## Coverage
`check_agents_md` walks the repo-root `AGENTS.md` and every `AGENTS.md` directly inside a module directory under `modules/` - prefix `m_`, `x_`, `b_`, `l_` or `c_` - at any depth: required sections per kind, no frontmatter, other module names, template placeholders left outside code, the root's framework block verbatim against the seed including its version, and a character-count warning on module charters that never fails a commit. An `AGENTS.md` anywhere else is not a charter and is not covered, which is why no other tree carries one. `internal/` directories are never chartered, and module-shape's gate fails a charter found inside one.

## DONE means
- `python3 .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py .` exits 0 with the charter counted and zero violations, and
- every weight warning was either acted on or answered - the length is worth it - rather than scrolled past, and
- the diff shows none of the review-only Smells.
