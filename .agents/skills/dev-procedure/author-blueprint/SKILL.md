---
name: author-blueprint
description: >
  Use when starting a new blueprint for design work, writing a topic spec, or
  updating a blueprint's progress - the procedure for everything under
  blueprints/. Covers deciding whether the work needs a blueprint, asking
  before opening a folder, gathering evidence before writing the problem,
  writing the vision as a story and keeping design out of it, listing
  features nobody asked for in the status file, carrying a decided question
  until its rule lands where it is enforced, and the read-back a blueprint
  gets before it counts as done.
metadata:
  category: dev-procedure
  version: "11"
  requires: "blueprint-format, sancheck-impl, generate-registry"
  gates: check_blueprint_format
---

# Author a blueprint

## When
Any work under `blueprints/`: opening a new blueprint folder, writing a topic spec, rewriting a file that readers find hard to follow, flipping progress after implementation, or retiring a finished or superseded spec or blueprint folder. Also when a blueprint turns out to be wrong mid-implementation - amending it in the open is this procedure, quietly deviating from it is not. What a finished blueprint file looks like, and the reasons behind every writing rule used below, is blueprint-format and its [contract](../../dev-pattern/blueprint-format/references/blueprint-format.md), which this procedure requires.

## Steps
1. **Decide whether this needs a blueprint at all.** Work inside one module that does not change how the system is designed usually does not: a blueprint is for changes whose shape a reader would otherwise have to reconstruct from the diff. If the work is larger than that and no blueprint folder covers it, say so before implementing rather than after.
2. **A new blueprint folder is never created unasked - propose it and wait.** If the request was "blueprint this" or "write a blueprint for X", that is the permission and you proceed. If instead you concluded mid-task that the work deserves a blueprint, stop and say so: name what the blueprint would cover, why the work is too large to leave as a diff, and what the first topic spec would be. Then wait for an answer. A blueprint folder gets listed in REGISTRY.md and read by every later session, and the human may want a different scope, a different split, or to design it with you. This is the charter's "Ask before creating anything permanent."
3. **Gather the evidence before writing the problem.** Read the code, configuration, history and logs of whatever the work replaces or changes, and write down each fact with where you saw it: what exists, what broke, what a number is. Collect the owner's own words for the things involved - the names they use are the names the files will use. A problem you have not verified is a guess, and a vision built on a guess persuades nobody who checks. When the design changes a product, also trace one real request through that product's code as it is today - what it sends, what it reads back, how its stop or cancel reaches the work, what an outside system does for it on the way - because a consumer section written from memory breaks exactly at those seams. When the `Workflow hooks` table in `REGISTRY.md` lists a `before-work` procedure whose `When` condition holds, run it here to ground existing code facts before drafting.
4. **Find the one root cause.** Sort the facts from step 3 into symptoms and ask what single condition produces most of them. If no single cause covers them, the work may be several blueprints; say so before writing on.
5. **Create the folder and its three required files** by copying blueprint-format's `assets/templates/`. Topic specs come as detail arrives.
6. **Write `00-VISION.md` as a story**, in the order its template lays out: what the work produces, the situation today with every named thing introduced, the root cause with symptoms as examples, the alternatives a reader would raise, the end state as answers mirroring the problems, then limits and non-goals of the idea. Test every sentence: would it stay true if the design changed and the goal did not? If not, move it to the architecture file or a spec.
7. **Write `01-ARCHITECTURE.md` as the shape**: the pieces in a diagram, the directory tree, one entry per piece linking its spec, and one real request from the consuming product walked through the pieces as a sequence diagram. When an entry grows into paragraphs, move it into a topic spec.
8. **Write one topic spec per piece**, with each requirement as a heading stating it, so someone who reads only the spec and its Assumes links can implement the piece. When a piece defines a new public interface, put a thin typed signature stub (any language) under `stubs/` in the blueprint folder and point to it from the topic spec instead of duplicating full method tables in Markdown; move the stub into `modules/` when implementation begins and remove `stubs/` before marking the blueprint `built`.
9. **Mark every feature that answers no observed problem as waiting for the owner.** Design it in its spec if useful, say in that section that it waits for a yes, make sure declining it means only deleting its code, and list it in the Open table of `90-STATUS.md`. Ask the owner about the table as a whole rather than one feature at a time.
10. **Write every decided question into a decision section of the file that raised it**, and treat it as a to-do. When its rule has moved into the charter, skill, pattern or code comment that enforces it, delete the blueprint's copy in the same change. Nothing outside the blueprint folder ever cites one.
11. **Keep `90-STATUS.md` short and current**: one bold sentence for the state of the whole work, step states, one next action, the Open section, and the evidence that finished steps were verified.
12. **Write for a reader who was not in the room.** Run the "only this file" check in [sancheck-impl](../sancheck-impl/SKILL.md), which lists the quiet ways a conversation leaks into a file.
13. **Read each file back as its worst reader**, in passes:
    - read only the headings, top to bottom - they should give the file's argument, and a heading that teases instead of states gets rewritten;
    - read only the bold phrases - they should tell the story, and a paragraph with no bold point or with several gets fixed;
    - ask of the file: what problem does it answer, what changes because of it, and what still waits for a decision - each answer should be findable in one place;
    - check every summarising sentence - a count, an "always", a "that is the whole X" - against the detail under it, and every term that is not ordinary English for an italic definition at first use, a link, or the owner's own word;
    - render every mermaid diagram once, since the gate checks node ids and not syntax.

    Do not dispatch a fresh-reader subagent unless the user asks for it: [verify-fresh-reader](../verify-fresh-reader/SKILL.md) costs a subagent per file, so running it is the user's decision. Separately, when the `Workflow hooks` table in `REGISTRY.md` lists an `after-work` procedure whose `When` condition holds, run it here to audit the finished blueprint and any `stubs/` against existing modules and patterns.
14. **Run the gate, and regenerate the registry** whenever a status line changed or a blueprint file was added or removed, since REGISTRY.md lists blueprint statuses: follow `generate-registry`.
15. **Retire a finished, superseded or abandoned blueprint file or folder** in three passes instead of leaving stale files in `blueprints/` or moving them into `project/playground/`:
    - **Rules and ongoing constraints** - anything code or agents must still obey, including why a rejected alternative stays forbidden - move into the module charter (`AGENTS.md`), the relevant skill or pattern, or a comment beside the code it constrains. Never place binding rules in a `README.md`.
    - **Background, original intent and assumptions** - why the design took this shape and what changing premise would justify revisiting it - move into the module's own `README.md` (which is exempt from gates and must never link to charters, skills, patterns or `REGISTRY.md`), or into the relevant skill's `references/` when the work is about a framework procedure or pattern rather than one module.
    - **Delete the retired file or folder** once every decision section has landed, update any markdown links in remaining files that pointed to it so `check_cif_references` stays clean, and regenerate `REGISTRY.md`. Git history keeps the full deleted text.

## Edge cases
- **Every blueprint folder is held to the full format.** The three required files, the topic-spec slots, the Assumes line and the section markers all apply. A folder missing one of them is unfinished, and the gate fails it.
- **A file that will not fit its slot** is usually the wrong shape rather than proof the slots are wrong. Detail goes in a spec, progress in `90-STATUS.md`, a rule others must obey in the charter, skill or pattern that enforces it. If it fits none of those, ask before inventing a number.
- **The owner finds a file hard to read.** Write a second complete version of the whole file beside the first, where the owner can open both, and let them compare whole files rather than sections; ask what made one easier and apply that. Replace the file only after the owner picks.
- **Rewriting an existing blueprint for readability** keeps its substance. A term changes only to the owner's word or with the owner's approval, and every rename is listed in the report so it can be reverted.
- **Work that reveals the blueprint is wrong** stops and says so. A blueprint quietly diverged from is worse than no blueprint, because it still looks like the truth.
- **Retiring a blueprint** follows step 15 and must lose nothing still needed. If deleting a file would lose a rule or premise someone needs later, move it to its permanent home first, then delete the blueprint; do not keep it alive as a store of past decisions or copy it into `project/playground/`, which is disposable scratch.

## DONE means
- any new blueprint folder was asked for and agreed to before it was created, and
- every claim about today's system traces to something read in step 3, and
- `python3 .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py .` exits 0, every warning was fixed or consciously accepted, and the read-back passes of step 13 were actually done, and
- every feature nobody asked for is in the Open table of `90-STATUS.md`, not written as agreed, and
- every decision section whose rule has landed has been deleted, and
- when retiring files, every rule and assumption worth keeping has moved per step 15 and no broken links remain, and
- REGISTRY.md was regenerated if any status line changed or any blueprint file was added or removed.
