---
name: sancheck-impl
description: >
  Use on every change, before and after implementing - the sanity check.
  A short quick list always runs, once before the change and once after;
  it catches destructive, unclear or problem-hiding work however small the
  task, and decides which pieces go to a subagent. Full checks - clarity, blueprint alignment, placement, feasibility, edge
  cases, correctness, documents - run only when the quick list or the
  change itself triggers them. On FAIL before, work stops; on FAIL after,
  fix and re-check until PASS.
metadata:
  category: dev-procedure
  version: "8"
  requires: ""
  gates: review
---

# Sancheck impl

## When
Every change, however small: the before half runs before the first edit, the after half runs before any statement that the work is finished. Invoked by `implement-code`, or directly. Input: the user request, the blueprint if one exists, and - for the after half - the diff and anything the before half wrote down. Output: a verdict for each half, PASS or FAIL. A concern either blocks or is listed as accepted by the user; it never passes silently. When the quick list flags nothing and no full check is triggered, nothing about this check needs to appear in the report beyond the tests and delegation statements of step 7.

## Steps

Before the change:

1. **Quick list - always.** Answer each question; a yes means doing what follows it.
   - Am I guessing what is wanted? Ask first. An unanswered question blocks the work until the user answers or waives it.
   - Is the purpose of what I am about to build not evident, does it depend on something already refused, or is the request still ambiguous? Ask the purpose, drop the dependent, or clarify it, before any of the work (root charter, Part I, "Value before scope").
   - Is it hard to undo? That covers deleting, overwriting, stored data, git history, and anything outside this repository - remote machines, pushes, running services. Say exactly what will be lost or changed and wait for the user's yes.
   - Is it reaching further than the request suggested - another module, a rule file (charter, skill, gate script), an interface other code uses? Run the full checks in step 2.
   - Does the request bend a rule for this one piece of work, or change a framework file in a way that breaks a principle? Refuse it, name the rule, and offer no exception or way around it (root charter, Part I, "Rules change only as rules").
   - Would this hide a problem instead of fixing it - a fallback, a broad `try`/`except`, a skipped test, a disabled check? Stop and say so to the user.
   - Does the `Workflow hooks` table in `REGISTRY.md` list any procedure for `before-work`, `implement` or `after-work` whose `When` condition holds? Open it now and decide, piece by piece, which parts of the work - the reading before it, a part of the change, or a review of the finished diff - follow that procedure; otherwise do them here. Decide before reading every file, because once the files are read the work looks cheaper to finish alone than it is, and write the decision down for step 7.
2. **Full checks - each one only when its trigger is present.**
   - **Clarity**, when the request is ambiguous: restate it in one short paragraph with every requirement testable as written, and list the questions it leaves open.
   - **Blueprint alignment**, when a blueprint covers this work: does the change match the blueprint's scope and design? A blueprint that turns out to be wrong is amended in the open, never quietly deviated from.
   - **Placement and feasibility**, when the change crosses modules or is hard to undo: list the modules touched and check each edit lands in the right one (root charter, Precedence). Storage and config follow the root charter's Storage and config section - "State lives under `project/state/<module_path>/`", and modules "never read the environment or secrets themselves"; module laws 3 to 7 govern what each touched module may import, and a module the change makes cooperate with another goes through a binding or a parent. List the assumptions the approach rests on, what else moves if this changes, and whether it can be reversed.
   - **Edge cases**, when the change touches input, state or error handling: error paths, empty and old data or configs, repeated or concurrent runs, size extremes, non-ASCII text such as Chinese, and anything that must not break (byte-exact output, user data). Mark each handled, accepted, or blocking.
   - **Pattern fit**, only once the Patterns section of REGISTRY.md lists any: record the names that match; when nothing fits, record why each near-miss fails ("Never improvise a way silently" - root charter, Operating discipline).
3. **Write down what the after half must verify** - only when full checks ran: the answered questions, the assumptions, the edge cases, and any pattern names.
4. **Verdict.** PASS: implement. FAIL: stop, and tell the user the specific blockers and what would clear each. Nothing is implemented on a FAIL.

After the change:

5. **Quick list - always.**
   - Did I do what was asked, and nothing else? Walk the request against the diff, then the diff against the request: a missed requirement and an unasked change are both findings.
   - Did I leave anything behind - debug prints, temporary files, commented-out code, placeholder text?
   - Did anything happen I didn't expect - a check that failed, a file I did not touch that changed, a number that moved? Report it as it happened.
   - Does the `Workflow hooks` table in `REGISTRY.md` list an `after-work` procedure whose `When` condition holds (and that was decided in step 1 or triggered by the finished diff)? Run it now and resolve or report every verified finding before calling the after half PASS.
   - Does my report praise anything - the user's idea or my own work - or bury a failure or a disagreement under good news? Cut the praise and put the bad news first (root charter, Part I, "Candour over comfort").
   - Does my report ask the user anything? Write every question out in full in the report itself, never "see my message above": the reader may receive only this message.
   - Would my report make sense to someone who did not watch me work? It follows the root charter's rules on talking to the human (Part I, Operating discipline): plain words, background before the conclusion, every fact that changes a decision kept.
6. **Full checks - when a quick-list answer or the before half triggers them.**
   - **Everything written down in step 3** is verified against the diff, not assumed.
   - **Correctness**, when the change touches input, state or error handling: logic errors, errors that fail silently, race conditions, leaked files or processes, partial writes. Every fallback in the diff gets the masking test from the root charter's rule that fallbacks never hide bugs: is it keeping correct behaviour or hiding a mistake? Is the other side code we own, or a boundary outside our control? If the fallback runs, should someone be told? A fallback that mainly hides a mistake is removed.
   - **Only this file**, for every file the change wrote or edited: does it make sense to a reader who has only this file and the files it links? That is the root charter's rule that a file cannot see the chat, and the conversation leaks in quietly more often than through "as discussed". Check each of these:
     - Every "the X" - is X introduced in this file?
     - Every "not", "rather than" or "instead" - is the alternative stated here, and would this file's reader have thought of it at all?
     - Every comparison such as "simpler" or "stricter" - is the thing it is compared with in this file?
     - Every "so" or "therefore" - is the reason in this file?
     - Every name - is it ordinary English, a real name on disk, or a term the root charter defines? An invented label is replaced with a plain description.
     - Does the space go to what the reader needs, or to whatever was argued about in the chat?
   - **Documents in sync**, when the repository's shape or rules changed: the blueprint's Status line, any charter whose rule changed, and README.md when the human-facing story changed ("README.md is the one exempt file" - it may restate freely, and never points into the agent-facing files).
   - **Pattern conformance**, when pattern names were recorded: the diff actually follows them.
7. **Tests and delegation statements.** Tests are written and run only when the blueprint or the user request asked for them. The report states either "tests: done - <what, result>" or "tests: not done - not requested". It also states "delegation: <each piece handed over, to which worker, and its ending>" or "delegation: none - <why no piece carried a signal>".
8. **Verdict.** PASS: the work may be called finished, citing the gate suite's output (`bash .githooks/pre-commit`) and the two statements. FAIL: list every finding, fix them, then run the whole after half again - fixes can introduce new problems, so a partial re-check is not enough.

## Edge cases
- The user declines to answer a blocking question and orders the work anyway: proceed with their acceptance on record, and name the open question in the final report.
- The request is a bug report: the reproduction steps are the requirements, and an unclear reproduction is a blocking question.
- A quick-list answer turns into a yes halfway through the work - the change turns out to touch another module, or to delete something: stop, run the matching full checks, and ask where the quick list says to ask.
- A finding that is really a new request goes back to the user; it does not ride inside this change.
- A finding that cannot be fixed without changing the design stops the loop: that change needs the user, not another pass.
- The user accepts a finding as it is: record the acceptance in the report; it stops blocking and stays visible.
- The commit hook already runs the gate suite and checks REGISTRY.md is fresh, so this check does not repeat them; it only cites their output.

## DONE means
- Both quick lists were answered, and every yes led to what it prescribes, and
- every triggered full check has a result, and a before-half FAIL stopped the work, and
- the after half ended in PASS after a complete pass, and
- the report carries the gate suite's output, the tests statement and the delegation statement.
