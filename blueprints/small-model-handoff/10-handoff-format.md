# Small-model handoff — handoff format

Status: draft

Assumes: [01-ARCHITECTURE.md](01-ARCHITECTURE.md) for where rendering sits, and [00-VISION.md](00-VISION.md) for the names.

## 🎯 What this topic has to achieve

The handoff is the only instruction the worker sees. It has to be short, the same shape every time, and still able to carry the lines one model has been shown to need.

- A reader can tell a valid handoff from an invalid one by its section headers alone.
- The same model record, files, check, and catalog lines render the same headers, file list, check, do-not lines, quirk lines, and signature lines. The Task sentence is the one free sentence.
- The rendered handoff is at most half as long as the patch, counted in characters, or the planner writes the assignment. Half is a trial maximum.
- The handoff contains no function body the worker is being asked to write.

## 🧩 How it works

The specimen below is assignment B from [13-test-plan.md](13-test-plan.md). It shows the sections that are always present when they have a line to carry.

```text
Task: Implement validate_handoff so the stated check passes.
Files:
- sample/validate.py
Check: python3 -m unittest sample.test_validate
Do not:
- create a file
- add a dependency
Pointers:
- sample/test_validate.py:test_missing_task — cases the function must reject
- sample/test_validate.py:test_accepts_smoke — a handoff the function must accept
```

A second rendering of that assignment, for a model record that has one quirk line and signature lines turned on, adds only the marked lines:

```text
Pointers:
- sample/test_validate.py:test_missing_task — cases the function must reject
  def test_missing_task():
Quirk:
- report the stated check's failure and stop
```

| Section | When it appears | What a line holds |
|---|---|---|
| Task | Always | One sentence. The only free prose. |
| Files | Always | One path the worker may write. At least one. |
| Check | Always | One command, the stated check. |
| Do not | When a catalog line was selected | One line copied from the constraint catalog. |
| Pointers | Always | `path:symbol — why`, at least one. |
| Quirk | When the model record has a quirk line | One line copied from that record. |

Any other header, including a header a planner invents for one task, is an invalid handoff. An empty copy of Do not or Quirk is omitted, not sent as a bare header.

A signature line is not a section. When the model record's `excerpt` field is `on`, one line — the `def` or signature of that symbol — sits indented under the pointer. The body of the symbol is never included. The worker may read the pointer's file. The signature is there for a model the measurements showed goes wrong with a path alone.

Rendering drops lines in a fixed order when the text is over half the planner's estimate of the patch, and it never drops Task, Files, or Check:

1. Signature lines, all of them.
2. Pointers, from the end of the list. Pointers in the files being edited stay ahead of pointers in other files, so the end of the list is the other files.
3. Do-not lines, from the end, except a line this model has already failed, which stays.
4. If the text is still over half the estimate, the planner writes the assignment and no worker is called.

The planner's estimate of the patch length is used only to decide whether to send. The run block in [12-model-record.md](12-model-record.md) stores that estimate and the real patch length. A handoff under half the patch on the estimate, and over it on the real patch, does not count toward a decision to hand that class off again.

A constraint that changes pass or fail belongs in a do-not line. The Task sentence names the work. It is not a second place to hide a project rule.

## ⚖️ Decisions

- **The trial maximum is half the patch, counted in characters.** A handoff almost as long as the patch has not stayed short. Half stands in until [13-test-plan.md](13-test-plan.md) has ratios from real runs. This rules out sending a handoff longer than the patch, and it rules out treating half as a measured constant. Changing it means editing this decision after those runs.
- **The closed set is the six rows of the table above, and signature lines are not a seventh section.** New kinds of advice have no header to live in. This rules out a free-form prompt, and it rules out a prompt whose every line is frozen, because quirk lines and catalog lines are selected per model and per assignment from stored lists.
- **The worker reads only Files and Pointers paths.** Those reads are the related code the handoff points at, so the handoff does not paste them. Half the patch applies to the handoff text, not to the bytes the worker then reads. A project rule that was not a do-not line is not something the worker can go find. This rules out a worker that browses the rest of the tree.

## ⚠️ Risks and edge cases

- A tiny edit loses on half the patch, because the handoff is longer than the patch. That result means the planner writes it. It is not a broken format.
- The estimate can be wrong. The run block keeps both numbers, and a sent handoff that comes out over half the real patch does not count toward handing that class off again.
- A do-not line this model has failed, kept while others are dropped, can by itself exceed half the estimate. The planner then writes the assignment.
- The first fixtures are English. The handoff is UTF-8, so a catalog line in another language is legal; it is not part of the first trial.
