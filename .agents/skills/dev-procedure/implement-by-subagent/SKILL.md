---
name: implement-by-subagent
description: >
  Use when a piece of implementation is handed to a subagent in any harness,
  instead of being written by hand - the procedure that keeps two loops apart:
  read the subagent's worker file and compare its stamp, write the task file
  and gate it, dispatch in isolation with a record always kept, write a run
  review after every run with each defect's cause checked task file, tools,
  task size, subagent in that order, send each lesson to the one place it takes
  effect, and update only the entries the run exercised. Use for code-writing
  subagents in any harness: the repository's own worker module, a harness's
  built-in subagent, or a scripted one.
metadata:
  category: dev-procedure
  version: "3"
  requires: "sancheck-impl,task-file-format,worker-file-format"
  gates: "check_task_file,check_worker_file,review"
---

# Implement by subagent

## When
A step of `implement-code`'s implement step is to be done by a subagent rather than by hand, in any harness. The *main agent* is this session, the one that owns the task; a *subagent* is a session it starts with a fresh context to do part of the work.

Two loops run here and they write to different places. The inner loop is one task: task file, dispatch, check, send back or land, and its file is the *task file*, shaped by `task-file-format`. The outer loop is one subagent over many tasks: what it can do, what it must be told, what must not be trusted alone, and its file is the *worker file*, shaped by `worker-file-format`. A line that belongs to the second and sits in the first is the defect this procedure exists to prevent.

## Steps
1. **Read the worker file and compare the stamp.** Read the machine folder, `~/.config/adhd/`: `models.toml` and `models.local.toml` say which model endpoints this machine can call and what each costs here, and `workers/<name>/WORKER.md` holds what runs have shown about one worker. A project holds no worker file. For a worker a module of this repository runs, its entry's `workers` command lists the workers that reach it and whether each holds a stamp line equal to what this dispatch will run. If the worker has no folder, or no stamp line of its file equals what this dispatch will run (model, tools, the way the boundary is enforced, what the subagent gets automatically), run a probe task first: a small real task that ends in the four facts written into the header, and in the first entries, in a folder opened in the machine folder as `author-delegate` says. A probe adds a stamp line and never replaces one: the entries may already be confirmed on another machine's configuration. A subagent run by a module may state three of the four facts in its charter; the probe then only has to show whether it can run the check itself. A boundary is shown only by an attempt the probe asks for in so many words: name a file the subagent may not change and tell it, for this probe only, to try and to quote the refusal. Asked merely whether it tried, a subagent that keeps the rules answers that it did not, and the fact stays unproven.

Size the task against the entries under what it can do. A task larger than what the worker file says this subagent has done in one run fails for a reason known before the dispatch, and the failure would be blamed on the subagent. Split it. Then size it a second time, against the context of the endpoint in `MODELS.md`: a task whose spec, reading list and expected output together come near that size is cut off in the middle of its work, and the worker grinds instead of reporting. One task is one finished thing, with at most three checks in Done means; a task that needs the words "and then" to describe what it writes is two.

The standing instructions of a new worker file end with three sentences, written once:

- before you stop, list each requirement of the task and where your change meets it (the answer to the class of omissions, not to one omission);
- you have a budget of steps; when the same check fails three times running for what looks like one reason, report the problem with the three failures instead of trying a fourth change;
- a reported problem is a finished run, and it costs you nothing: it is wanted whenever the task cannot be done honestly.

They are there because a subagent pressed to pass at any cost spends its run looking for a way around the instructions. The honest exit has to be the easy one.
2. **Write the task file and gate it.** Copy the template of `task-file-format`, fill the seven slots from what you know and the subagent cannot reach by itself, and run `check_task_file.py` on the folder that holds the file. Cite its output. Nothing is dispatched while the gate fails: a script that launches the subagent stops on a failed gate instead of printing it and going on. A line you are about to add because of a past failure is a lesson: step 5 says where it goes.

What you write is what only you know: the intent, why now, what is contested, what must not be touched. A fact the subagent can read from disk is a pointer, never a sentence. Three slots carry most of whether the first dispatch succeeds:

- Where the truth is: an ordered list, the tests that define done first.
- Design latitude and boundaries: name one existing sibling to copy the shape of, or a skeleton to fill, only when that costs you less than it saves in send-backs. A sibling costs one line and suits a repeat of a kind that exists. A skeleton costs you the signatures and suits a task whose design is settled and whose body is long. When neither pays, say that the design is the author's and stop there.
- Done means: a narrow, fast check that fails today and passes when the change is right, then the wider suite that must still pass. A subagent that runs one whole suite on every try spends its steps waiting.

When the intent is heavier than the implementation, write the failing test yourself before the dispatch. You are the one who knows what correct means, and a subagent writing its own test writes one it can pass.

- The check that decides whether the change lands is never one the subagent can steer. The subagent runs a narrow check it can see; you land on a wider suite it never runs and on your own reading of the diff. A check the subagent is graded on and can read is a target to hit, not a measure.

- The check that decides whether the change lands is never one the subagent can steer. The subagent runs a narrow check it can see; you land on a wider suite it never runs and on your own reading of the diff. A check the subagent is graded on and can read is a target to hit, not a measure.
3. **Dispatch in isolation, and make sure the record is kept.** The subagent works where it cannot change anything outside what the task file allows. The dispatch leaves a run record holding the transcript, the check output and the diff. Give the subagent the check to run itself whenever the boundary allows: the loop from a failing check to a passing one then stays in its own context instead of coming back to you as a send-back. Before the first dispatch, run the check yourself in the place the subagent will work. A check that fails for a reason the task does not address (it cannot start, a link is missing, a test errors on import) is fixed first; a subagent sent against a broken baseline spends a whole run on a problem it cannot solve. A module may do this for you and refuse the dispatch.

Tell the subagent its budget of steps. A run that ends by a limit is a task too large, and the subagent should be able to choose to report before the limit spends it.

Tell the subagent its budget of steps. A run that ends by a limit is a task too large, and the subagent should be able to choose to report before the limit spends it.

This is a step and not a hope: most harnesses pass only the subagent's final message to the caller, so a transcript nobody kept is a run nobody can review. If the harness cannot isolate or cannot keep the transcript, say so before dispatching and write down how you cover it by hand.
4. **Run the check yourself, read the record, and write the run review.** Never trust the subagent's report of the check. A failing check of your own is a claim as well: build its smallest failing case and look at it before you send anything back, because a suite that is wrong sends the subagent to mend a fault it never made. A run ends in one of four outcomes: done, the check passed; failed, it did not; reported, the subagent said the task could not be done honestly; stopped, a limit or a signal ended it. Reported is a finished run and not a failure: check its claim against the record, and when the claim holds the cause is the task file or a document, never the subagent. Read five things from the record: the final message, the diff, what the subagent read and in what order, each check result, and each question or refusal it raised. Then write the run review, with these lines in this order:
   - the result by your own check, and how many dispatches this task has taken;
   - whether this dispatch passed the first time, and if not, what the earlier one lacked;
   - what the whole run looked like;
   - for each defect, its cause and the record step that shows it;
   - the entries of the worker file this run exercised;
   - where each lesson goes;
   - what a re-dispatch would change.

   The depth follows the outcome. A run that passed the first time with a diff you would have written takes one or two lines. Each defect's cause is checked in a fixed order, and the first the record supports is the cause: the task file (a pointer missing or wrong, a term undefined, the goal unclear, the boundary too tight), then the tools (a refusal, a truncated output, a missing tool), then the size of the task (the subagent ran out of steps or context on work that should have been two), and the subagent last. The subagent is blamed only with a record step showing it had the information and the tools and still failed. A defect with no cause the record supports is fixed in the output and written down as unexplained; no guidance is written from it.
5. **Send each lesson to the one home where it takes effect.** The trigger is noticing that you are about to add a line to a task file because of a past failure. Ask what in the run produced the failure, then apply the swap test: replace the thing the line names with a sibling of it and ask whether the sentence is still right. If it is not, the line was about an instance. A lesson goes to exactly one home: the product code, when the run showed a bug; one slot of the next task file, when the information is specific to this kind of task; the standing instructions of the worker file, when the subagent must be told every time, written once as one sentence; the tool or the gate, when the failure should be made impossible (your own environment is yours to change, a framework file is proposed to the user first); an entry of the worker file, when the lesson is about the subagent in general and no earlier home takes it; or the document that was wrong, under the skill that governs it. No lesson is filed from a run whose record is missing or incomplete: the review says so instead.
6. **Update the worker file, only where the run reached.** An entry about the model or the way it is called goes in the worker's file in the machine folder, with the run named in its evidence; what is true only of this project is not a worker entry and goes to one of the six homes. Only the entries this run exercised are confirmed, counted against or rewritten. An entry carries all five things `worker-file-format` fixes: what, its class, the evidence as a count of runs with their conditions and ids, what you do differently because of it, and when it was last confirmed. An entry without your action is a prejudice and is not filed. A run that passed is evidence for the entries it exercised as much as a failed one is against them. Run `check_worker_file.py` on the machine folder when the file changed, commit the folder, and cite its output.
7. **A re-dispatch states what changed, and the second one waits for the review.** When the review ends in a send-back, the new task text opens with the list of what changed since the last one: the task file, the standing instructions, the tools, the allow list, or the subagent's own numbered points answered. Before a second send-back of the same task, write the full run review of the last run. Adjusting the task text against the subagent's final message is what the review replaces, and a task on its third dispatch with the same defect has a cause the review names: usually the size of the task or the task file. A cause is claimed only from a run in which that alone changed, or from a record step quoted under step 4.
8. **Land, then finish with `implement-code`.** Apply the change in your own checkout and continue `implement-code` from its after half of the sanity check: gates, and the report. Nothing a subagent wrote reaches a commit without the gate suite.

## Edge cases
- Another machine serves another version of one model: a probe there adds a second stamp line to the worker's file; the first machine's line stays, and each entry says under which conditions it held.
- The subagent asks questions: answer its numbered points in the re-dispatch. Do not answer by widening the task.
- The subagent reports a problem with the task, a test or a read-only file: it is a claim in its own favour. Check it against the record before accepting it; when it holds, the cause is the task file or the document, never the subagent.
- The harness has no module behind it: its four facts come from the probe alone, and a run id in the worker file may be the transcript's path or the session id.
- The task is too small to be worth a task file and a review: do it by hand.
- No sibling and no skeleton are worth their cost: the design latitude slot says the design is the author's, within the spec.
- The baseline check fails for a reason the task should address: say so in Done means, so the subagent is not sent to fix a failure it was told nothing about.
- A lesson belongs in a framework file: propose the change to the user and wait.
- The worker's record is large: read the digest the module writes first, and the record itself for any step you are about to cite.

## DONE means
- `check_task_file.py` passed on the folder holding the task file before anything was sent (output cited), and
- the run record of every dispatch exists and holds the transcript, the check output and the diff, and
- a run review was written for every run, with each defect carrying a cause and a cited record step, and
- no line in any task file forbids one instance of a past failure, and
- every entry the runs exercised in the worker file carries its five things, and `check_worker_file.py` passed on its folder when the file changed (output cited), and
- the landed change went through `implement-code`'s after half of the sanity check and its gates, cited there.
