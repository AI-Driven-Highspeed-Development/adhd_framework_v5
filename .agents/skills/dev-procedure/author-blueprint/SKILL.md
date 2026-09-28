---
name: author-blueprint
description: >
  Use when starting a new blueprint for design work, writing a topic spec, or
  updating a blueprint's progress - the procedure for everything under
  blueprints/. Covers deciding whether the work needs a blueprint, asking
  before opening a folder, the order the files get written in, carrying a
  decided question until its rule lands where it is enforced, keeping the
  status current, and the self-read a blueprint gets before it counts as done.
metadata:
  category: dev-procedure
  version: "6"
  requires: "blueprint-format, sancheck-impl, generate-registry"
  gates: check_blueprint_format
---

# Author a blueprint

## When
Any work under `blueprints/`: opening a new blueprint folder, writing a topic spec, or flipping progress after implementation. Also when a blueprint turns out to be wrong mid-implementation - amending it in the open is this procedure, quietly deviating from it is not. What a finished blueprint file looks like is blueprint-format, which this procedure requires.

## Steps
1. **Decide whether this needs a blueprint at all.** Work inside one module that does not change how the system is designed usually does not: a blueprint is for changes whose shape a reader would otherwise have to reconstruct from the diff. If the work is larger than that and no blueprint folder covers it, say so before implementing rather than after.
2. **A new blueprint folder is never created unasked - propose it and wait.** If the request was "blueprint this" or "write a blueprint for X", that is the permission and you proceed. If instead you concluded mid-task that the work deserves a blueprint, stop and say so: name what the blueprint would cover, why the work is too large to leave as a diff, and what the first topic spec would be. Then wait for an answer. A blueprint folder gets listed in REGISTRY.md and read by every later session, and the human may want a different scope, a different split, or to design it with you. This is the charter's "Ask before creating anything permanent."
3. **Create the folder and its three required files** by copying blueprint-format's `assets/templates/`. Topic specs come as detail arrives.
4. **Write `00-VISION.md` first**, in reading order - what the work produces, the problem, what done looks like, the limits, the non-goals - and stop before mechanism.
5. **Write `01-ARCHITECTURE.md` as a map**: the shape, the pieces, and a link per piece to where its detail lives. When a bullet grows into paragraphs, move it into a topic spec.
6. **Write every decided question into a decision section of the file that raised it**, and treat it as a to-do. When its rule has moved into the charter, skill, pattern or code comment that enforces it, delete the blueprint's copy in the same change. Nothing outside the blueprint folder ever cites one.
7. **Keep `90-STATUS.md` short and current**: step states, one next action, and the evidence that finished steps were verified.
8. **Write for a reader who was not in the room.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md), which lists the quiet ways a conversation leaks into a file.
9. **Read each file back as its worst reader.** Check every summarising sentence - a count, an "always", a "that is the whole X" - against the detail under it, because a confident headline quietly contradicted by its own paragraph is the defect this writing produces most. Check every term that is not ordinary English for a definition beside it or a link to one. Do not dispatch a fresh-reader subagent unless the user asks for it: [verify-fresh-reader](../verify-fresh-reader/SKILL.md) costs a subagent per file, so running it is the user's decision.
10. **Run the gate, and regenerate the registry** whenever a status line changed, since REGISTRY.md lists blueprint statuses: follow `generate-registry`.

## Edge cases
- **A folder that predates the format** keeps its shape; only its status lines are brought into line. It opts into the full format by gaining a `90-STATUS.md`, in one deliberate commit rather than being half-migrated by whichever file someone touched.
- **A file that will not fit its slot** is usually the wrong shape rather than proof the slots are wrong. Detail goes in a spec, progress in `90-STATUS.md`, a rule others must obey in the charter, skill or pattern that enforces it. If it fits none of those, ask before inventing a number.
- **Work that reveals the blueprint is wrong** stops and says so. A blueprint quietly diverged from is worse than no blueprint, because it still looks like the truth.
- **Retiring a blueprint** must cost nothing. If deleting it would lose reasoning someone still needs, that reasoning was a rule nobody promoted: move it into the charter, skill, pattern or code comment that enforces it, then delete the blueprint. Do not keep it alive as a store of past decisions.

## DONE means
- any new blueprint folder was asked for and agreed to before it was created, and
- `python3 .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py .` exits 0, and the read-back step was actually done, and
- every decision section whose rule has landed has been deleted, and
- REGISTRY.md was regenerated if any status line changed.
