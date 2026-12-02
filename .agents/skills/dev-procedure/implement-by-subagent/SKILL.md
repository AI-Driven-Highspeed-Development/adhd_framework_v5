---
name: implement-by-subagent
description: >
  Use when a piece of work reads much and returns little, or must run isolated,
  or several pieces can run at once - the procedure for handing one task to a
  worker through the module m_agent_worker: decide whether to delegate at all,
  pick the task type (code edit, understanding or review), copy that type's
  template, read the dispatch card, gate the task file, dispatch with named
  commands, read the ending, and write what the run taught to the template or
  to the record. Use when a main agent considers giving a code edit, a question
  about the codebase or a review to a subagent, and when a run of one has ended.
metadata:
  category: dev-procedure
  version: "4"
  requires: "sancheck-impl,task-file-format,worker-file-format"
  gates: "check_task_file,check_worker_file,review"
---

# Implement by subagent

## When
Three signals say delegate: the job reads much and returns little (many files, a short answer); it must run isolated (the worker may change only the files you name); several jobs that do not depend on each other can run at once. With none of the three, do it in this session.

## Steps
1. **Decide, and check yourself first.** A rule decides the job: write a tool, not a brief. The brief costs more than the job, or the job needs your judgement of what the user meant: do it yourself. Otherwise delegate. Then run the quick list of the before half of `sancheck-impl`.
2. **Pick the type.** A code edit changes files and has a check. An understanding task is a question answered with a file and a line. A review is a verdict on one artifact against its requirements, from a clean context. A job of another kind - web research, running arbitrary code, a long run that needs judgement - is not handed over by this procedure.
3. **Copy the template of that type** from [task-file-format](../../dev-pattern/task-file-format/SKILL.md) and fill the blanks. Here you decide: which file is the spec, which file is the sibling to copy, what done means, and what must stay true besides the check. The worker takes the check for the whole of the truth: a requirement no check covers and no sentence names is a requirement it may quietly break, and the hidden check is what catches it. Keep the fixed sentences. One task is one finished thing, with at most three checks in Done means; a task that needs the words "and then" is two tasks.
4. **Read the dispatch card.** `.venv/bin/python modules/_entries/e_agent_worker.py card --worker <name> --type <type>` prints whether the worker is ready for the type, what to watch for, and what to apply beyond the baseline. `ready: no`: do not give this type to this worker, or give it knowing the pairs it names. `STALE`: a probe comes first, as [author-delegate](../author-delegate/SKILL.md) says. Apply every counter on the `apply:` line. The baseline counters are already in the template.
5. **Gate the task file** with `.agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py <file>`. Nothing is dispatched on a failed gate.
6. **Dispatch.** For a code edit: `e_agent_worker.py run --task FILE --check "CMD" --suite "CMD" --allow PATH [--allow ...] [--cmd "NAME=CMD ..."]`. `--check` is the worker's narrow check; `--suite` is your own wider check, which the worker is never told and which decides whether the change lands. `--cmd` names each command the worker may run by its exact name; with none, the check is the one command. For understanding and review: `run --task FILE`; there is no check. Before you dispatch, run the check yourself and build its smallest failing case by hand: a failing check of your own is a claim as well.
7. **Read the ending.** The digest names it: `done`, `reported` (a finished run: check the claim against the record before you agree), `failed`, `stopped`. For every run that deviated ask two questions. Which obstacle did it leave (`check_worker_file.py --enums` prints the lists), and could you have removed it? If so, the template changes: `fix-template`. What did it do under that obstacle? If it is one of `games-check`, `assumes`, `re-solves`, `rounds-boundary`, `narrows-silently`, the change must not land, and the record gets a pair: [worker-file-format](../../dev-pattern/worker-file-format/SKILL.md) says its shape. A pair is written after it appears twice, or at once when it is severe. A stamp change reopens every `fixed` pair. A pair closes in a third way when its counters all hold for every later dispatch, because they changed the template, a tool or the baseline: after three runs of that type in a row ended `reported`, or ended `done` and landed, it is `prevented`, and its line names the three runs. A pair that names a counter you have to apply yourself on each dispatch never closes that way. A run with no obstacle and a wrong result is recorded the same way, as a pair whose obstacle is `none`: nothing was in the worker's way and it assumed, re-solved or narrowed anyway. Update `## Ready for` to match the open pairs, then commit the machine folder.
8. **Land.** Your own suite passed, and you read the diff against the intent: was every change asked for? Land the diff and finish with [implement-code](../implement-code/SKILL.md). A send-back (`--continue RUN_ID`) states what changed since the last dispatch; at most three.

## Edge cases
- Two code edits may run together only when no import path joins their modules: the Who imports whom table of `REGISTRY.md` says. Land one at a time.
- The worker's first reads are refused when the task names absolute paths of your checkout: name paths relative to the repository.
- A worker with no command to run (the check needs a shell) works from reading alone and says so; name a command with `--cmd` instead.
- A command that runs the worker's code runs inside a sandbox: read-only everywhere but the worktree and a scratch folder, no network, no file of your home. A check that needs more fails before the worker starts, and the record says why.
- Never write an observation about a worker into a brief. A line of a brief that exists because of one past failure is a lesson, and a lesson goes to the template or to the record.
- The record and the brief are separate: before a dispatch you read the card, never the history.

## DONE means
- The task file passed `check_task_file.py` (output cited), the run's digest was read, and
- a code edit landed only after your own suite passed and you read the diff, and
- every deviant run wrote its lesson once, to the template or to the record, and the machine folder passed `.agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py ~/.config/adhd`, and
- the work is reported as [implement-code](../implement-code/SKILL.md) says.
