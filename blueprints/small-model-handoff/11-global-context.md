# Small-model handoff — global context

Status: draft

Assumes: [10-handoff-format.md](10-handoff-format.md) for the handoff fields, and [00-VISION.md](00-VISION.md) for stated check and project check.

## 🎯 What this topic has to achieve

The worker sees catalog lines this assignment can break, up to a cap stored for that model, and does not see the rest of the project. Which lines fill the cap is chosen per assignment from the catalog.

- Every do-not line in a handoff is a copy of a catalog line, not a sentence written for that moment.
- Every catalog line has a project check the worker is not shown.
- The model record caps how many do-not lines, how many pointers, and whether signature lines are included.
- The planner selects lines inside those caps. It does not raise the caps for one task.

## 🧩 How it works

The catalog is a references file of the pattern `handoff-format`, specified here until that pattern exists. The starting catalog has the two lines the first fixtures can violate:

```text
id: no-new-file
line: create a file
check: every path in the diff is listed under Files

id: no-new-dependency
line: add a dependency
check: dependency files are unchanged
```

`line` is the only field copied into the handoff. `check` is how the planner, reviewing the diff, decides the line was broken. `id` is how the model record names a line this model has failed before.

Selection for one assignment:

1. Take every catalog line this change can violate.
2. Sort them so lines this model has already failed, listed by id in the model record, come first.
3. Keep only as many as the record's `max_do_not`.
4. Build pointers the same way, up to `max_pointers`: symbols in the edited files first, then symbols outside them. Each pointer says why the assignment needs it.
5. Add signature lines only when the record's `excerpt` field is `on`.
6. Hand the text to the renderer in [10-handoff-format.md](10-handoff-format.md), which may still drop lines to meet half the planner's estimate.

The caps and the `excerpt` field are set by the testing prompts in [12-model-record.md](12-model-record.md), not by the planner looking at a single task. A model that fails the project check without a signature line, and passes with one, gets `excerpt` set to `on`. A model that fails more often when the caps are raised keeps the lower caps.

A project check that fails while its do-not line was absent, and passes after that line is added, is evidence the line is earning its place. A project check that already passed with the line absent means the line is not selected for that model on later assignments of the same kind, unless a later run fails it.

## ⚖️ Decisions

- **Context is a catalog line plus a pointer, capped per model.** Pasting related source is the alternative that makes the handoff as long as the work, and it is the pasted arm in [13-test-plan.md](13-test-plan.md), used as a comparison and not as the format. This rules out attaching the charter, and it rules out the planner composing a fresh warning for each assignment.
- **The planner may not raise the caps.** The caps are the measured budget. Raising them for a hard task is how a single assignment silently turns into a pasted prompt. This rules out "a bit more context just this once" outside a new testing run that updates the record.

## ⚠️ Risks and edge cases

- A rule with no catalog line cannot be selected. The failure looks like a project check nobody wrote. Adding the line is a change to the catalog, done before the handoff, not inside the Task sentence.
- The starting catalog's two checks are comparisons the planner makes on the diff. They are not shell commands the worker could have been shown by accident.
- A line the assignment cannot violate is left out even when the model has failed it on a different kind of task. The record stores the failure by catalog id; selection still asks whether this assignment can violate it.
