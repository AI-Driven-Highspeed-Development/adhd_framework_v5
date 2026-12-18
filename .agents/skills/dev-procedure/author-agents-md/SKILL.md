---
name: author-agents-md
description: >
  Use when creating or editing any AGENTS.md file in this repo - the repo
  root constitution or any module charter (any nesting depth; modules hold
  code, child modules, or both) - and for the framework set as a whole:
  raising its stamp after a change to any of its files, upgrading a project
  from the seed, and publishing a set to the seed. Picks the kind from the
  path, copies the scaffold, composes the framework block for a root charter,
  fills the sections to the charter format, writes the stamp and the set
  hash with the tool, reads it back, and gates on the checkers.
metadata:
  category: dev-procedure
  version: "6"
  requires: "charter-format, sancheck-impl"
  gates: "check_agents_md,framework_set"
---

# Author an AGENTS.md charter

## When
Creating or editing any AGENTS.md - the repo root's, or a module's at any depth under `modules/`. What a finished charter looks like, for both kinds, is charter-format, which this procedure requires. The module laws a module charter describes compliance with are stated once, in the [root charter](../../../../AGENTS.md), Part I, section The module system; read that section before writing a module charter.

It also covers the framework set: the charter block plus the two skill folders that arrive with it from the seed, `dev-procedure` and `dev-pattern` under `.agents/skills/`. The stamp in the root charter's opening marker counts revisions of that whole set, and the marker's `set =` line is the hash of its files. Those two folders are the seed's in every project; a procedure or pattern that belongs to one project goes under another area.

## Steps
1. **Determine the kind from the path,** the same rule the gate uses: the repo root's `AGENTS.md` is the root charter; one directly inside a module directory under `modules/` - prefix `m_`, `x_`, `b_`, `l_` or `c_` - is a module charter. An entry is one file and has no charter.
2. **For a new charter, copy the scaffold** for its kind from charter-format's `assets/` (`root.md.tmpl` or `module.md.tmpl`) and fill every `__PLACEHOLDER__`. For an edit, keep the existing sections in place.
3. **For a root charter, compose Part I:** insert everything in charter-format's `assets/framework-charter.md.tmpl` after its comment header at the `__FRAMEWORK_BLOCK__` marker, verbatim. The stamp and the set hash in the opening marker are never typed by hand; the next-but-one step writes them.
4. **Write rules, not state — and pair every rule with a check.** Anything about what currently exists - children, versions, counts - belongs to REGISTRY.md; a rule that seems to need an exception is a deliberate change to the root charter, not a quiet deviation in this one. No rule, format, or mechanism enters the framework without a way to check it (a script where a script can judge, otherwise a named review or checklist item), because an unchecked rule teaches readers that rules are optional.
5. **Run the set tool:** `python3 .agents/skills/dev-procedure/author-agents-md/scripts/framework_set.py . --write`. It hashes the two skill folders and writes the stamp and the hash into the opening marker and the seed template's header, raising the stamp by one when the hash changed. Run it after any change to a file of the set, not only to the block, and commit what it wrote together with the change. The commit hook and the CI workflows are not part of the hash, because a project adds its own gate lines to them; `check_gates` fails when a framework gate is missing from them. With `--list` it prints every file of the set with its own hash, which is how a mismatch is traced to one file.
6. **Run the gates:** `python3 .agents/skills/dev-pattern/charter-format/scripts/check_agents_md.py .` and `python3 .agents/skills/dev-procedure/author-agents-md/scripts/framework_set.py . --check`.
7. **Read it back with only this file - mandatory before claiming done.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md) on the charter and fix every hit in place, then re-run the gates.

## Edge cases
- **Changing the framework set** is done in the project where the framework is being developed: change the files, run the set tool, commit, then publish to the seed as described below.
- **Publishing a set to the seed.** In the seed checkout, sync the set from the developing project: replace the seed template and mirror the two framework skill folders (`dev-procedure` and `dev-pattern`, deleting entries removed from the set) while leaving everything outside those two folders untouched. Then replace everything between the markers of the seed's own root `AGENTS.md` with the block of the developing project's, markers included, and align the seed's commit hook with the framework gates (adding new ones and removing lines for skills moved out of `dev-*`), because `check_gates` fails in the seed when a gate the set names is run nowhere or when a hook line names a removed script. Run the set tool there with `--check` and never with `--write`: the hash must already equal the marker's, because it is the same set. Commit in the seed with the stamp in the message.
- **Upgrading a project from the seed.** The whole set moves or none of it does; a project may also stay on its stamp and keep working.
  1. Read the project's stamp and the seed's. Equal, and the set tool's `--check` is green: nothing to do.
  2. Copy from the seed into the project: the block, wholesale, replacing everything between the markers, and mirror the two framework skill folders (`dev-procedure` and `dev-pattern`, deleting entries removed from the set) while deleting nothing under `ops-*`, `domain-*` or anywhere else of the project's own. Leave the project's own lines in the commit hook and the CI workflows alone, removing only hook lines for scripts moved out of `dev-*` (a module's `--update` re-adds them at their new path when the project uses that module); `check_gates` fails when a framework gate is missing or a hook line names a removed script.
  3. Regenerate `REGISTRY.md` and `.gitignore` with their generators.
  4. Run the whole gate suite. Green: commit, holding only the set and what the generators rewrote. Red: stop and hand the FAIL list to the owner - an old project may need its own modules restructured for the new gates, and that is the owner's change to order, never the upgrade's to make.
  5. A project whose own copy of this skill is older than the seed's is upgraded by reading this skill from the seed checkout and following it against the project's path.
- **The suite is red on the two gates that read the machine folder after an upgrade.** `check_models.py` and `check_worker_file.py` read `~/.config/adhd`, and a record there in an older shape fails them. Pull the machine folder first: that is a fault of the folder and not of the project, and nothing in the project is changed for it.
- **Never copy one framework file into a project on its own.** The stamp and the hash move together with the set, so a block without its skills, or a skill without its stamp, fails the set check until the rest of the set arrives.
- **A module with no code of its own** - one that only groups child modules - still gets a full charter.

## DONE means
- `check_agents_md.py .` exits 0 with the new or edited charter counted and zero violations, and
- `framework_set.py . --check` exits 0 with zero violations, and
- the charter was read back with only itself and its links; for an upgrade or a publish, also the gate suite's green line in the project or in the seed, and the commit that holds only the set and what the generators rewrote.
