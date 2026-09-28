---
name: verify-fresh-reader
description: >
  Use ONLY when the user asks for it by name. Never run it on your own
  initiative, and never as an automatic step in another procedure: each run
  dispatches a subagent per file and the user pays for it, so the decision
  to spend that is theirs. When asked, it dispatches a reader with zero
  context and no links, asks what problem the document solves, what the next
  action is and what it assumes the reader knows, then scores the three
  answers as defects. The readability instrument for prose no script can
  verify - a blueprint file, a charter, a SKILL.md, a references doc, a README.
metadata:
  category: dev-procedure
  version: "2"
  requires: ""
  gates: review
---

# Verify a document with a fresh reader

## When
**On explicit user request only.** This test is not required before any work counts as done, and no other procedure may invoke it. The reason is cost: running subagents without an explicit user request incurs unnecessary API expense. Expect to be asked when a document has already confused a human, which is the moment the test is worth its price.

Applies to any document someone other than its author must act on: a blueprint file, a charter, a SKILL.md or its references, a README. This skill is the one place the test is defined; the procedures that write documents point here and never run it on their own. Input: one file. Output: three recorded answers plus a defect list - a judgement no script can make, which is why this skill's gate is the literal `review`. Readability cannot be linted, so when it is checked at all it is tested: "Docs make rules known; gates make them true." (root charter, Part I: Operating discipline) leaves prose with no enforcement arm, and the cheap substitute an agent owes on every document is the author's own read-back in `author-skill` and `author-agents-md`, not this.

## Steps
1. **Fix the unit under test: exactly one file.** The question this test answers is whether *this document* stands up alone, so bundling two files answers it for neither - the reader silently repairs one from the other, which is exactly the repair a real reader will not have available. Test a set of files by running the test once per file.
2. **Dispatch a reader that is actually empty.** A subagent whose entire input is that one document, none of your session context, no summary of what you intended, and an explicit instruction not to follow links or open any other file. The instruction matters: a reader that resolves a link has answered the questions with knowledge the document only pointed at, and the point of the test is to measure what the document itself delivers.
3. **Ask the three questions, and only those three.** What problem does this document solve? What is the next action it asks of you? What does it assume you already know - list every term or reference you could not resolve. Three questions because each maps to one failure mode (wrong purpose, unusable instruction, missing context); a fourth question invites the reader to review the document instead of reading it, and a reviewer's opinion is not evidence about a reader's experience.
4. **Score the answers against the defect rules, honestly.** A wrong problem statement is a defect - the reader named what the document actually communicated, and that is what it says regardless of what you meant. A next action the reader could not execute is a defect, and so is a document that asks for work but produced no next action at all. An unresolvable term is a defect only where the document neither defines it inline nor links it: linking is what the language rule requires, and this reader was deliberately denied links, so its list of unfamiliar terms is read against what the document offers - a term with a link beside it is compliance, a term with nothing beside it is a defect. Evaluate answers strictly against the defect criteria to ensure an accurate signal.
5. **Fix real defects in the document, never in the prompt.** Define the term at first use or link it to its single canonical home, put the problem where the reader hits it first, make the next action executable with what the document names. A defect answered by telling the next reader more is not fixed - the next reader gets no prompt, only the file.
6. **Re-run the whole test with a new reader.** The reader who saw the earlier draft is no longer fresh, and fixes interact: a definition added in one section changes what the opening now implies. Re-running the entire check ensures that clarifying one section does not create confusion elsewhere.
7. **Record the three answers of the final run.** They are the evidence this test produces - the record that a reader who knew nothing arrived at the right problem, a doable next action, and no unresolvable term. An unrecorded run is indistinguishable from a run that never happened.

## Edge cases
- **The author cannot be the reader.** Knowing the material makes every gap invisible: nobody can simulate having forgotten what they know, and re-reading your own file only re-reads the version in your head. The author's own read-backs that `author-skill` and `author-agents-md` require catch the cheap misses and are still worth doing; they cannot catch this class, which is why the reader must be a separate, uninformed process.
- **A reader that read anything else has voided the run silently.** Followed link, inherited session context, opened a neighbouring file to be helpful - the answers now look better than the document is, and nothing in the output says so. Ask the reader what it opened; anything beyond the document under test means the run is discarded and a new reader dispatched. A contaminated test run produces a false sense of clarity, hiding real readability gaps.
- **A document that directs no work** - a rationale file that is no longer edited, a reference doc - still answers the next-action question: what the reader should do with the knowledge, or when to come back to it. "Nothing" is a legitimate answer only if the document is genuinely terminal; if the author expected the reader to go somewhere next and the reader did not see where, that is the defect this question exists to catch.
- **A fix that belongs in another document.** When the unresolvable term is defined elsewhere, define it elsewhere and link it from here - restating it locally creates the copy that drifts ("Cite, never restate." - root charter, Part I: Operating discipline). The link is a real fix even though this reader was told not to follow it, because the rule the test measures is define-or-link, not define-here.

## DONE means
- The three answers from the final run are recorded verbatim, naming the document they came from, and
- every defect found is either fixed in the document or recorded as explicitly accepted with its reason, and
- that final run used a reader that had never seen the document and confirmed it opened nothing else, and
- the user asked for this run. Nothing else in the repository may list this skill as a step, and a document is never blocked from being done because this test was not run.
