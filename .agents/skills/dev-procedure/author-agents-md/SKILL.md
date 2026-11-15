---
name: author-agents-md
description: >
  Use when creating or editing any AGENTS.md file in this repo - the repo
  root constitution or any module charter (any nesting depth; modules hold
  code, child modules, or both). Picks the kind from the path, copies the
  scaffold, composes the framework block for a root charter, fills the
  sections to the charter format, reads it back, and gates on the checker.
metadata:
  category: dev-procedure
  version: "5"
  requires: "charter-format, sancheck-impl"
  gates: check_agents_md
---

# Author an AGENTS.md charter

## When
Creating or editing any AGENTS.md - the repo root's, or a module's at any depth under `modules/`. What a finished charter looks like, for both kinds, is charter-format, which this procedure requires. The module laws a module charter describes compliance with are stated once, in the [root charter](../../../../AGENTS.md), Part I, section The module system; read that section before writing a module charter.

## Steps
1. **Determine the kind from the path,** the same rule the gate uses: the repo root's `AGENTS.md` is the root charter; one directly inside a module directory under `modules/` - prefix `m_`, `x_`, `b_`, `l_` or `c_` - is a module charter. An entry is one file and has no charter.
2. **For a new charter, copy the scaffold** for its kind from charter-format's `assets/` (`root.md.tmpl` or `module.md.tmpl`) and fill every `__PLACEHOLDER__`. For an edit, keep the existing sections in place.
3. **For a root charter, compose Part I:** insert everything in charter-format's `assets/framework-charter.md.tmpl` after its comment header at the `__FRAMEWORK_BLOCK__` marker, verbatim, and put the template's version in the opening marker.
4. **Write rules, not state.** Anything about what currently exists - children, versions, counts - belongs to REGISTRY.md; a rule that seems to need an exception is a deliberate change to the root charter, not a quiet deviation in this one.
5. **Run the gate:** `python3 .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py .`
6. **Read it back with only this file - mandatory before claiming done.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md) on the charter and fix every hit in place, then re-run the gate.

## Edge cases
- **Framework upgrades:** replace the framework block in the root charter wholesale from the seed template; never hand-patch inside the markers. The gate flags any drift, including a stale version, until you do.
- **Changing the framework block itself** is a framework change: edit the seed template and the root charter's block together, identically, and bump the version in both the template's `Version:` line and the opening marker.
- **A module with no code of its own** - one that only groups child modules - still gets a full charter.

## DONE means
- `check_agents_md.py .` exits 0 with the new or edited charter counted and zero violations, and
- the charter was read back with only itself and its links.
