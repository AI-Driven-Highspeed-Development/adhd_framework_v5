---
name: implement-code
description: >
  Use when implementing code changes in this repo - the standard
  implementation procedure: read and question the request/blueprint, the
  before half of the sanity check, pattern check, implement inside the
  laws, tests only when they exist for this work, the after half of the
  sanity check, gates, and a report with the explicit tests statement.
metadata:
  category: dev-procedure
  version: "8"
  requires: "sancheck-impl"
  gates: "check_skill,check_gates,check_agents_md,verify_modules,generate_registry,check_cif_references,check_blueprint_format,check_env_reads,check_config,generate_gitignore,check_gitignore"
---

# Implement code

## When
Any code change in this repository, planned or not. This is the standard loop: read the request and question what is unclear, run the before half of `sancheck-impl`, check patterns, implement inside the module laws, run tests only when they exist for this work, run the after half of `sancheck-impl` until PASS, then gate and report.

## Steps
1. **Read and question.** Read the user request and the blueprint (if any) fully. If anything is wrong or unclear - ambiguous scope, contradictions, missing information, false-looking premises - ask clarifying questions rather than guessing (asking early avoids expensive rework). Work does not start while a question stands unanswered (the user may waive, on record). When the `Workflow hooks` table in `REGISTRY.md` lists a `before-work` procedure whose `When` condition holds, check it here before opening every touched file yourself.
2. **Check the blueprint.** Look for an active-status blueprint covering this work under `blueprints/`. With one, implement against it and keep its Status line true. Without one: proceed, and tell the user plainly ("no blueprint found; proceeding without one"). When the work spans several modules or changes how the system is designed, also suggest writing the blueprint first.
3. **Before half of the sanity check: run the before steps of `sancheck-impl`.** Its quick list always runs; its full checks run when triggered. If it returns FAIL - STOP and feed the findings back to the user. No implementation happens on a FAIL. On PASS, carry forward whatever it wrote down for the after half.
4. **Pattern check - before designing.** Read the Patterns section of REGISTRY.md (the live cheat sheet). Conform to matching patterns; cite their ids; nothing fits - the constitution's pattern-first discipline applies ("Never improvise a way silently"): record why each near-miss fails, then stop and put the new or extended pattern to the user before writing it, per the charter's "Ask before creating anything permanent". Registering a pattern fixes how this class of problem is solved from now on, so the near-miss list is what you hand over, not a finished pattern file. Consult the live table, never memory, because patterns are added and changed.
5. **Implement.** Placement per the precedence rule (root charter, Precedence); storage and config exactly as the root charter's Storage and config section states - "State lives under `project/state/<module_path>/`", and modules "never read the environment or secrets themselves". Scratch from trying the change by hand - a throwaway database, sample input, generated output - goes in the module's `tmp/` under its state path, or in `project/playground/<module_path>/` when it is worth keeping for a while; never in `/tmp`, a home folder or anywhere else outside the repository, where nobody knows who owns it. If the `Workflow hooks` table in `REGISTRY.md` lists an `implement` procedure whose `When` condition holds, this step may be handed over under that procedure and return here at step 8, with the change applied in this checkout.
6. **Tests - only if they exist for this work.** If the blueprint or the user request asked for tests (or the blueprint says to run the project's suite), run `run-tests` and carry the results forward. If not: skip entirely - the report's tests statement will say "not done - not requested". Never write unrequested test suites, never run tests silently and leave them out of the report.
7. **Move anything the work decided to where it is enforced.** A question answered while implementing - a mechanism chosen, an alternative rejected, a rule discovered - goes into the charter, skill or pattern that will hold it to account, or into a comment beside the code it constrains, in this change rather than later. Decisions recorded only in diffs or chat logs are easily overlooked in future work. Document rules and constraints directly where they are enforced.
8. **After half of the sanity check: run the after steps of `sancheck-impl`.** This includes any `after-work` procedure listed in `REGISTRY.md`'s `Workflow hooks` table whose `When` condition holds. If it returns FAIL - fix the findings and run the whole after half again; the loop ends only on PASS, because a fix can introduce a new problem that a partial re-check would miss.
9. **Gates before saying it is done.** Run the gate suite (`.githooks/pre-commit` runs it at commit; the list lives in the root charter, Part II). Cite gate output, not prose. Regenerate REGISTRY.md if the repo's shape changed.
10. **Report with the tests statement.** The report states explicitly "tests: done - <what, result>" or "tests: not done - not requested", alongside the gate output, the pattern-conformance statement, and the requirement-walk result.

## Edge cases
- No blueprint and the user wants to proceed anyway: proceed, but the no-blueprint notice is not optional - proceeding without acknowledging the missing blueprint risks undocumented drift.
- Implementation reveals the blueprint is wrong: stop and say so; a blueprint is amended in the open, not quietly deviated from.
- This skill names no specific pattern, because it applies to every kind of change; the Patterns table is the list to consult. A skill that does name one follows the skills format contract's rule on naming a pattern skill.
- A sanity-check finding that is really a new request goes back to the user; it does not ride inside this change.

## DONE means
- The gate suite exits 0 (cited in the report that says the work is done), and
- the after half of `sancheck-impl` returned PASS after a complete pass, and
- anything the work decided now lives where it is enforced - a charter, a skill, a pattern, or a comment on the code it constrains - and
- the report carries the tests statement (done or not done - explicitly), the pattern-conformance statement, and the requirement-walk result, and
- the blueprint's Status line, if a blueprint exists, reflects reality.
