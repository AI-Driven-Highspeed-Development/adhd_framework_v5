---
name: author-pattern
description: >
  Use when writing, changing or removing a pattern skill - a skill under
  .agents/skills/<area>-pattern/ that fixes the shape one kind of thing takes
  in this project. Covers when a pattern may exist at all (two concrete
  places named up front, and the user's yes), filling the scaffold to the
  skill format, giving the pattern its own gate and fixtures, and asking
  before a pattern is changed or removed.
metadata:
  category: dev-procedure
  version: "3"
  requires: "skill-format, sancheck-impl, generate-registry, run-tests"
  gates: "check_skill, check_gates, check_cif_references, generate_registry, review"
---

# Author a pattern

## When
Writing a new pattern skill, changing what one requires, or removing one. A pattern skill is a skill whose folder is `dev-pattern/`, `ops-pattern/` or `domain-pattern/` under `.agents/skills/`; the root charter's Pattern-first discipline makes work that matches it use it as-is. What a finished pattern skill looks like is skill-format, which this procedure requires. A rule only one module needs is not a pattern; it belongs in that module's charter or in a comment beside its code.

## Steps
1. **Name two places that will use it.** Before writing anything, name two concrete places where the pattern will be followed: files that exist, or places a blueprint under `blueprints/` already describes. Two places are the evidence that the problem recurs; with one, the rule goes into that module's charter or a code comment instead. The places are named in the proposal, not in the skill, so later deleting that code does not make the pattern invalid.
2. **Ask first, unless asked.** Propose the pattern to the user: the problem, the two places, the pattern skills that nearly fit and why each fails. Then wait for a yes - the root charter's "Ask before creating anything permanent". A user request to write this pattern is already the yes.
3. **Copy the scaffold** `assets/pattern-SKILL.md.tmpl` from skill-format to `.agents/skills/<area>-pattern/<name>/SKILL.md`, and fill every placeholder to skill-format's contract. `<area>` is `dev` for codebase structure, `ops` for running a deployment, `domain` for one product area.
4. **Show the way, don't describe it.** The way holds real code or an excerpt of real code; a whole starting file goes in `assets/` and is linked from there.
5. **Give it a gate when a script can see a Smell.** No rule, format, or mechanism enters the framework without a way to check it (a script where a script can judge, otherwise a named review or checklist item), because an unchecked rule teaches readers that rules are optional. Write the check in the pattern's `scripts/` - stdlib only, exit 0 when clean, one `FAIL <label> <path>:<line>: <reason>` line per finding - add it to `.githooks/pre-commit`, and name it in `metadata.gates`. Put a legal and an illegal tree under `assets/fixtures/` and a case in the gate self-tests, as `run-tests` describes.
6. **Point the procedures at it.** Every procedure skill that creates or edits the kind of thing the pattern covers lists it in `requires`; others that mention it link to its folder. A bare name fails `check_skill`.
7. **Regenerate the registry** by following `generate-registry`, and check the new Patterns row reads well on its own: the question, the name, where it applies, what enforces it, and when to use it.
8. **Read it back with only this file.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md) on the skill and fix every hit.

## Edge cases
- **Changing what a pattern requires** changes every place that follows it. List those places in the proposal and ask first, the same as for a new pattern.
- **Removing a pattern is asked first too.** When nothing uses a pattern any more, propose removing it; the user may keep it, and then its description says so in the way skill-format's contract gives.
- **Two patterns both seem to fit** the same work: their When sections overlap. Propose tightening one of them; do not pick silently.
- **A Smell becomes checkable later:** add the script as the gate step describes and change `metadata.gates` from `review` to its name.
- **A pattern turns out to be needed in the middle of other work:** the first two steps apply as written - stop and propose; the skill is not written until the user agrees.

## DONE means
- `bash .githooks/pre-commit` prints `pre-commit: gate suite green`, which includes `check_skill` (the pattern skill's frontmatter and sections), `check_gates` (every gate it names is a script the suite runs), `check_cif_references` (its links), `generate_registry` (its Patterns row is current) and the pattern's own gate, and
- when it owns a gate, `run_gate_tests.py` passes with its new case, and
- the proposal named two places and the user agreed, or the user asked for this pattern, and
- the skill was read back with only itself and its links.
