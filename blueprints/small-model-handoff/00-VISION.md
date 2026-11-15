# Small-model handoff — vision

Status: draft

Assumes: nothing beyond the root charter.

## 🎯 What this work produces

A stronger model may hand pieces of a code change to smaller models. Pieces that name no file in common can be written at the same time. Each piece goes out as a short text in a fixed shape. The shape and the order of work are framework skills. A later session reads those skills, and the measurements written in this blueprint, and the stronger model writes a piece itself when the measurements say handing it off costs more.

The planner is the stronger model. It plans the change, chooses which pieces to hand off, and reviews what comes back. A worker is a smaller model that writes one assignment. An assignment is one worker's job, and it names the only files that job may change. The handoff is the text the planner sends with that assignment.

## 🎯 The problem

Handing code to a smaller model looks cheaper until the planner's own time is counted, and the text that model needs is where the saving is won or lost.

- **Repair eats the saving.** A worker can return quickly, and the planner then spends the difference explaining the task, reading the patch, and fixing it. Wall time of the worker alone does not say whether the handoff was worth sending.
- **Pasted context is as long as the work.** Pointing at a path and a symbol keeps the handoff short. Pasting the related source makes the handoff as large as the code the worker was asked to write, which removes the reason to hand the work off.
- **Right for the handoff, wrong for the project.** The stated check is the command written in the handoff. The project check is a command the worker is not shown; it stands for a rule of the whole project. A patch can pass the stated check and still break that rule, because the handoff never mentioned it.
- **A vague handoff cannot be repeated.** If the instructions are free prose, the next session cannot rebuild them, and a failure cannot be traced to a particular line.
- **A frozen handoff cannot absorb a quirk.** A quirk is a habit one model has already shown on a testing prompt, such as claiming success when the stated check failed. A quirk line is one short instruction kept because adding it changed that model's result. A handoff with no place for those lines cannot be adjusted, and a handoff that allows a new kind of section for each quirk cannot be compared across runs.
- **Nothing is saved.** Without a model record, the next session repeats the testing prompts and guesses again how much context to send. The model record is the file that later session loads.

## 🧩 Names

| Name | Meaning |
|---|---|
| Planner | The stronger model. Plans, chooses what to hand off, reviews the patch. |
| Worker | A smaller model that writes one assignment. |
| Assignment | One worker's job, with the only files that job may change. |
| Handoff | The text the planner sends with an assignment. |
| Stated check | The command written in the handoff. The worker is told to run it. |
| Project check | A command the worker is not shown. It stands for a project rule. |
| Quirk line | One short instruction kept because it changed one model's measured result. |
| Model record | The file a later session loads for one model: what to hand off, which quirk lines, how much context. |

## 🎯 What done looks like

- The handoff has a closed set of fields, specified in [10-handoff-format.md](10-handoff-format.md), and that specification is what the pattern skill `handoff-format` will say. A handoff that is sent is at most half as long as the patch, counted in characters, and the run records both lengths.
- How many pointers and project-rule lines go in that handoff is chosen from measurements of that model, specified in [11-global-context.md](11-global-context.md).
- Testing prompts write a model record in [12-model-record.md](12-model-record.md). A later session reads that file. A conclusion that should bind every session moves into the procedure skill `implement-handoff` or the pattern, and the blueprint's copy of it is then removed.
- The order for testing this, including a trial that writes no skill, is specified in [13-test-plan.md](13-test-plan.md).
- The planner writes an assignment itself when the model record does not say that handing it off costs less.

## ⚠️ Known limits

- The format does not discover the right amount of context. The amount comes from the test plan, per model, and is written in this blueprint.
- There is no state directory. A run that has not become a rule lives only while this blueprint is open.
- The planner still reads every patch a worker returns. Handing work off does not remove review.
- A project check catches only a rule someone has written a check for. A rule with no check is invisible to this system.
- Two assignments that name the same file are not given to two workers at the same time.
- Half the patch, and the minimum number of runs in the topic specs, are trial values. They stay trial values until [13-test-plan.md](13-test-plan.md) has results.

## 🚫 Non-goals

- **A module.** The root charter, Part II, says "It carries the constitution, the skills, and the gate suite, and it contains no product." This system is how the framework's planner hands work to a smaller model. It is a procedure skill and a pattern skill. It is not a module, and it has no composition root, no `project/config/` file, and no `project/state/` directory.
- **Writing those skills in this change.** The blueprint names them. Authoring them is later, after the manual trial, and follows the procedures that already write skills.
- **Weight changes.** Adjustment is quirk lines in the handoff, not a change to the model's weights.
- **One text for every model.** The fixed fields mean the same thing for every model. Which optional lines appear is per model record.
- **The worker planning.** The worker does not choose its files, its check, or a second assignment.
