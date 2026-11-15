# Small-model handoff — architecture

Status: draft

Assumes: [00-VISION.md](00-VISION.md) for the problem and the names. The skill folders this map draws follow [skill-format](../../.agents/skills/dev-pattern/skill-format/SKILL.md).

## 🧩 The shape

The planner is the framework's stronger model, following a procedure skill. The procedure renders each handoff in the shape the pattern skill fixes. When two assignments name no file in common, the harness runs those workers at the same time. The model record in this blueprint supplies the quirk lines and the limits on how many lines go in. The planner reviews the patches, then writes the result back into the record.

In the diagram, `procedure` is the procedure skill `implement-handoff`, `pattern` is the pattern skill `handoff-format`, `handoffA` and `handoffB` are two handoffs, `workerA` and `workerB` are two harness calls to the smaller model, and `record` is the model record kept in this blueprint.

```mermaid
flowchart TD
  planner[planner]
  procedure[procedure]
  pattern[pattern]
  handoffA[handoff]
  handoffB[handoff]
  workerA[worker]
  workerB[worker]
  record[record]
  planner --> procedure
  procedure --> pattern
  record --> procedure
  procedure --> handoffA
  procedure --> handoffB
  handoffA --> workerA
  handoffB --> workerB
  workerA --> planner
  workerB --> planner
  planner --> record
```

## 🧩 The pieces

Neither skill is created by this blueprint. The directory names are the proposal in the decision section below.

```
.agents/skills/
├── dev-pattern/handoff-format/
│   ├── SKILL.md
│   ├── references/constraints.md
│   ├── scripts/check_handoff.py
│   └── assets/fixtures/
└── dev-procedure/implement-handoff/
    └── SKILL.md
```

- **`handoff-format`** answers what a correct handoff looks like. The fields are specified in [10-handoff-format.md](10-handoff-format.md). The two cases that want this pattern are the specimen in that file and the tests in [13-test-plan.md](13-test-plan.md).
- **`references/constraints.md`** is the catalog of do-not lines. Specified in [11-global-context.md](11-global-context.md).
- **`scripts/check_handoff.py`** reads a handoff file and fails an illegal header. The procedure runs it on the text it is about to send.
- **`assets/fixtures/`** holds the testing assignments, specified in [13-test-plan.md](13-test-plan.md).
- **`implement-handoff`** is the order: test, decide, render, review, admit a quirk line. It lists `handoff-format` in `requires` and does not restate the fields. The record it reads and writes is specified in [12-model-record.md](12-model-record.md).
- **The model record** is a block in [12-model-record.md](12-model-record.md), one per model id, for as long as that question is open. It is not a directory under `project/`.

The harness is whatever tool is running the planner. The procedure asks it to run a worker on the handoff and to give that worker only the listed paths. A harness that cannot limit those reads voids the run. The framework does not name a model server or an API key.

When the record does not authorize a handoff, the procedure tells the planner to write the assignment. The planner can finish the task with no smaller model.

## ⚖️ Decisions this shape rests on

- **This system is the two skills in the tree, not a module.** It governs how the framework's planner hands off code. A module is product code, and the root charter, Part II, says "It carries the constitution, the skills, and the gate suite, and it contains no product." This rules out a directory under `modules/`, a composition root, a `project/config/` file, and a `project/state/` directory. The skill names are proposals. A different legal name, chosen before either skill is created, replaces the name in this tree.
- **Measurements stay in this blueprint until they become a rule.** Skills carry rules and procedures. A log of one model's runs is not a rule, and a state path belongs to a module. An admitted quirk line, or a class the planner must write itself, moves into `handoff-format` or `implement-handoff`, and the blueprint's copy is removed in that same change. This rules out a records directory that outlives the blueprint.
- **Assignments that run at the same time have disjoint file lists.** Overlapping files turn the saving into a merge. This rules out two workers writing one file.
- **The planner writes an assignment when the record does not authorize the handoff.** The planner has to be able to finish with no smaller model. This rules out a planner that is forbidden to write code.
- **The worker's file reads are limited to the handoff's paths.** Those reads are the related code the handoff points at. A worker that opens the rest of the tree has more context than the handoff measured, and that run is void. This rules out an open workspace for the worker. The field rules are in [10-handoff-format.md](10-handoff-format.md).

## ⚠️ Where this shape is weak

- The catalog starts with the two fixture lines in [11-global-context.md](11-global-context.md). Lines that cite a charter law are added when the pattern is written, by number, not by pasting the law.
- Half the patch, and the minimum run count, are trial numbers. Measured runs can force those decisions to change; the decisions name that.
- The skill directories do not exist yet. A harness that cannot restrict a worker's file reads cannot measure a handoff, and the procedure has no second way to limit context.
