---
name: author-skill
description: >
  Use when creating or revising a procedure skill anywhere under
  .agents/skills/<area>-procedure/. Decides whether the content is a
  procedure at all, picks the category and name, copies the scaffold, fills
  it to the skill format, reads it back, and gates on the skills checker
  before the skill may be called done.
metadata:
  category: dev-procedure
  version: "4"
  requires: "skill-format, sancheck-impl, generate-registry"
  gates: check_skill
---

# Author a skill

## When
Creating a new procedure skill, or editing an existing one, under `dev-procedure/`, `ops-procedure/` or `domain-procedure/` in `.agents/skills/`. Skills are procedures for **editing and maintaining this repository**, used by AI coding agents and humans; they are not runtime doctrine, since "framework files and runtime packs never import each other" (root charter, Part I: Operating discipline). What a finished skill looks like is skill-format, which this procedure requires; pattern skills are written by following `author-pattern` instead.

## Steps
1. **Decide whether it is a procedure.** Sort every rule you mean to write by skill-format's line between the kinds. Rules about what a finished thing looks like go to that thing's pattern skill - an existing one, or a new one proposed through `author-pattern`. Know-how with no steps and no shape to enforce is a `references/` file inside the skill it serves.
2. **Pick the category and the name.** The area is `dev` for work on the codebase, `ops` for running a deployment, `domain` for one product area. The name starts with a verb from the closed set in skill-format's contract. If the name needs an "and", it is two skills.
3. **Copy the scaffold** `assets/procedure-SKILL.md.tmpl` from skill-format to `<area>-procedure/<name>/SKILL.md` and fill every `__PLACEHOLDER__`.
4. **List in `requires` the pattern skill of every kind of thing the procedure creates or edits,** and write steps that make the result match it rather than restating its rules.
5. **Name a real check in `gates`** - a gate script some pattern skill owns, a tool of this skill, or `review` when the output is a judgement no script can make - and make DONE means cite its output. No rule or mechanism enters the framework without a way to check it, because an unchecked rule teaches readers that rules are optional.
6. **Read it back with only this file - mandatory before gating.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md) on every file you wrote, and fix every hit in place.
7. **Run the gate and regenerate the registry,** since the Skills table lists every procedure skill: follow `generate-registry`.

## Edge cases
- **Renaming a skill** means renaming the directory and the `name` field together, then every `requires` that names it; the gate fails on each one missed.
- **A step keeps growing a list of what the result must contain.** That list is a shape: move it into the pattern skill for that kind of thing, and leave a step that says to match it.
- **A procedure that needs a script to check its result** needs a pattern skill to own that script, because a check inspects the finished thing, not the steps.

## DONE means
- `python3 .agents/skills/dev-pattern/skill-format/scripts/check_skill.py .agents/skills/<category>/<name>` exits 0, and
- the same checker on `.agents/skills` still exits 0 with the new skill counted, and
- `generate_registry.py . --check` exits 0.
