# Charter sections (deep reference)

Charters are prose for agents and humans. Machine metadata does not live in them: the charter kind is inferred from its path (repo root vs any `m_` module), and facts about the current state of the tree live in the generated REGISTRY.md (the module map produced by the repo's gate tooling). Every charter of a kind uses exactly the same headings, in order - the uniformity is what lets a reader open any charter and know its shape before reading a word.

## Terms used in this file

All module-system terms are defined once, in the root charter's Part I "The module system": module, `internal/`, port, injected parent handle, composition root, LCA routing, boundary test - consult it rather than re-deriving them here. The one charter-specific term:

- **Framework block**: the verbatim marker-delimited part of a root charter (Part I) owned by the ADHD framework, not the project; source of truth is the seed template in this skill.

## Root constitution (`AGENTS.md` at repo root)

The root charter is **composed of two visible parts**:

- **Part I — The ADHD framework**: the verbatim framework block (source of truth = `assets/framework-charter.md.tmpl`, embedded between `adhd:framework-charter` HTML markers, gate-checked verbatim, uncapped because the seed owns its length). Its `###` subsections are declared directly in the seed template. Never edit this block by hand in projects.
- **Part II — This project**: project-owned, unmeasured, but rules and pointers only — never inventories — and tightening Part I only.

Part II sections, in order:

| Section | Contains |
|---|---|
| `### What this repo is` | One-liner what this repo is + pointer to REGISTRY.md (the generated index) |
| `### Repository layout` | The standard dirs (`modules/` with `m_` + `internal/`, `.agents/skills/` with its procedure and pattern skills, `blueprints/`) + any project-specific top-level dirs |
| `### Root names` | `none`, or a table the tree gate reads: one root filename, kind `entry` or `tool`, and why that name has to sit at the root. This is the one list a charter holds, because the gate has nothing else to compare the directory against |
| `### Enforcement gates (this project)` | Which gates run before claiming work is done (exact commands); "prose tells, tools verify" |
| `### Skills index (this project)` | Pointer to `.agents/skills/` categories and this project's entry-point skills |

## Module charter (`modules/<...>/m_<name>/AGENTS.md`, any depth)

One shape for every module charter - a module holding only code, only child modules, or both fills the same sections; non-applicable ones say "none" or "no module children" and stay present.

| Section | Contains |
|---|---|
| `## Purpose` | What this module is for, one line |
| `## Public surface` | What it exposes upward to its parent |
| `## Ports` | Capability categories it defines for children and/or implements for its parent - mechanism, never a named module ("anything implementing __PORT__"); "none" is fine |
| `## Mediation` | How messages between its child modules route through it (the subtree's LCA contract); "no module children" is fine |
| `## Parent protocol` | What it asks of its injected parent handle ("contracts down, instances up": parents define interfaces downward; children return implementations upward) |
| `## Inside` | Internal layout map: entry points, where tests live |
| `## Never here` | Sibling imports; identity-conditional logic; secrets |
| `## Local rules` | Tightenings of the root charter. "None yet" is fine |

## Anti-patterns (gate-checked where mechanical)

- Editing inside the `adhd:framework-charter` markers in a root charter - the framework block is verbatim-by-contract; upgrades replace it wholesale from the seed (gate substring-checks).
- Inventory in a charter: children lists, version tables, counts - belongs in the generated registry. Hand-written text carries laws and mechanisms only; generated files carry facts and state.
- Naming a specific child or sibling module anywhere in a charter - violates module law 4 (no expectations about other modules).
- Frontmatter or machine-readable blocks in AGENTS.md - the charter kind is inferred from the path; metadata belongs to module manifests if those are introduced.
- Overly long manuals: If a charter triggers the length warning, avoid arbitrarily compressing text. Instead, separate deep explanatory guidance from binding rules, moving tutorials and reference material into a skill's `references/` folder or docstrings. A charter that is long because it defines necessary rules remains acceptable if justified.
