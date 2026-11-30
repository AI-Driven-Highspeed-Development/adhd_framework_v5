---
name: worker-file-format
description: >
  What does a correct worker file look like, the one file of a worker's folder in the machine
  folder, holding what the main agent has learned about one way of reaching a
  model endpoint? Use when writing, editing or reviewing a `WORKER.md` under
  the machine folder - the endpoint it reaches, the opening lines, the
  stamp that decides whether a probe is due, the standing instructions sent
  before every task, an entry filed from a run review, the `Unknown.` line of a
  class with no entry yet, a harness-defined worker whose stamp parts are
  written `as the harness defines, unchecked`, and the `Probed: not yet` of a
  worker opened and never run - and by the procedure that dispatches work to a
  subagent, as the shape its rules about the stamp and the entries write into.
metadata:
  category: dev-pattern
  version: "3"
  requires: ""
  gates: check_worker_file
  applies-to: ".agents/delegate/*/WORKER.md"
---

# Worker file format

## When
Keeping the record of one way of reaching a model endpoint across many dispatches: the first run of a new worker, a run whose review produced a lesson about the worker rather than about the task, a dispatch about to be sent to a worker the main agent has used before, a change of model or tool set that makes an old belief about a worker doubtful, a worker the harness defines itself, a worker folder opened before anyone has run it, or a review of a worker file. The file that carries all of it is `WORKER.md`, the one file in a folder under the machine folder's `workers`, and it is the outer loop's document: the inner loop's document is the task file. This pattern fixes the opening lines, the standing instructions, the three classes a lesson goes into, and the three lines every entry carries. Whether a count is large enough to act on is the main agent's judgement, and the procedure that dispatches work to a subagent is what writes into this shape.

## The way
**The file is a folder, and the folder is the worker.** A worker run by a module in this repository and a worker the harness defines itself get the same folder and the same file, because the observations are of the same kind. The folder lives on the machine, not in a project: it sits beside `models.toml`, the endpoints the machine can call, in the folder `~/.config/adhd`, and it is the one copy of what runs have shown about that way of reaching an endpoint. Every project reads it there; no project holds a worker file of its own.

```
~/.config/adhd/
├── models.toml          # the endpoints, one table each
└── workers/<name>/WORKER.md
```

**The file opens with its lines, in this order.** A reader scanning the `workers` folder reads them and knows what it can call, on what endpoint, how, how far it can trust the answer, and when that was last checked.

```markdown
# Worker: Qwen on the local server
Endpoint: qwen-local
Called: run `python modules/_entries/e_pikmax_demo.py dispatch --worker qwen` with the task file path
Stamp: model = Qwen3-Coder-480B; tools = pikmax-tools v3; boundary = allow list in the tool adapter, plus one worktree per run; gets = the system text in the adapter, plus the module charter it is handed before the task
Probed: 2026-01-05, by run 20260105-1015
```

`Endpoint:` carries one endpoint name, written as the `models.toml` table writes it - a name, not an address, so the address lives in one file. `Called:` carries one line on how to call it: a worker a module runs names the command; a worker the harness defines names itself and stops, because its description, prompt and tools are the harness's to state and a copy is a second version that goes stale.

**The stamp is what a dispatch compares with what it runs.** It is four parts, written as `key = value` and separated by `;`; a stamp that matches means the entries were confirmed on what is running now, and a stamp that does not, or no worker file at all, means a probe task first.

| Part | The question it answers | The answer for the worker run by `m_agent_worker` |
|---|---|---|
| `model` | Which model | The model name in the endpoint's `models.toml` table |
| `tools` | Which tools, in which version | The module's own name for its tool set |
| `boundary` | What stops it touching what it was not allowed to | The allow list inside the tools, plus one worktree per run |
| `gets` | What is in its context that no task file wrote | The system text, and any file the entry adds before the task |

Wording changes are not stamp changes - rewording the standing instructions, tightening the check, sizing a task differently, all leave the stamp alone, because none of them changes what the worker *is*. **A worker the harness defines writes each part the harness owns as `as the harness defines, unchecked`**, and the standing instructions say that none of them is sent: the facts are the harness's, and the module's `workers` command compares a stamp it can read, not one it has to guess. The model part is not one of them: the model an endpoint serves is a fact `models.toml` states in the table the worker points at, so a harness-defined worker writes the model that table names. Its stamp is then complete with three parts written the harness way. A stamp whose four parts all read `as the harness defines, unchecked` answers none of the four questions the stamp exists to answer, and the next dispatch has nothing to compare it with.

**A file carries one stamp line for each configuration its entries were confirmed on.** A machine that serves the endpoint with a second model, a second tool set, a second tool adapter, serves the same worker under a second configuration, and the entries the runs have shown under both are true of both. Writing the second `Stamp:` line says that; writing the first line twice says nothing, and the gate fails the copy. A new configuration is added as a line, never by editing the first: an entry confirmed on what ran in January keeps its evidence when March runs a newer model.

**A worker opened and never run writes `Probed: not yet`.** `Probed:` otherwise carries the date of the probe and the run id that produced it; where the harness has no run ids, the line names the transcript file in its place. A date and a run id are asked for nowhere else, so a worker folder created ahead of its first probe is a folder the gate accepts.

**The standing instructions are written once, in this file.** The section `## Standing instructions` holds the text sent to the worker before every task. An entry that says the worker must be told something points at a sentence here instead of repeating it, so that changing the sentence changes every entry that leans on it.

**Every entry is a `### ` heading with three lines under it.** The heading is the claim, one sentence. Under it:

| Line | Holds |
|---|---|
| `Evidence:` | `<k> of <n> runs; conditions: <when it held>; runs: <run ids>` |
| `Lead action:` | What the main agent does differently because of the claim |
| `Last confirmed:` | `<date>, run <run id>` |

The count includes the runs that passed: a run that passed is evidence for the entries it exercised, exactly as a failed run is evidence against them. The conditions say when the claim held, which is what makes the count readable - `5 of 6` under a stated condition is a different belief from `5 of 6` with none.

**A class section is chosen by the remedy, and each feeds one decision.** The class is the section, never a line inside the entry; a line repeating it would be a second copy that can disagree with the first.

| Section | The remedy is | The decision it feeds |
|---|---|---|
| `## What it can do` | Nothing has to change; this is how large a task it takes | Whether to dispatch, and how to split |
| `## What it must be told` | Tell it every time | What the standing instructions say |
| `## What must not be trusted alone` | Block it, or look at it every time | The allow list, a gate, the item the run review looks at |

A class with no entry yet says so in one line starting `Unknown.`, and the full sentence is `Unknown. No run has shown it yet.` A section left empty reads as a silence, and a silence is the shape of a class nobody has looked at; writing the line is the cheapest way to say the runs so far found nothing.

**There is no shared file and no `Shared:` line.** The machine folder *is* the shared place: the one `WORKER.md` under `workers/` is read by every project on the machine, which is why the entries are written there and nowhere else. A file that still carries a `Shared:` line is a file from before the move; the line and the store it pointed at are gone.

Start from the template, never from prose: [assets/worker.md.tmpl](assets/worker.md.tmpl). It carries the opening lines, the standing-instructions section, and the three class sections, each holding one filled entry or the `Unknown.` line.

## Smells
Caught by `check_worker_file`, each as a FAIL line:

- `worker-name-missing` - no `# Worker: <name>` title line. Name the worker the file is about; a file nobody can name is a file nobody can find.
- `endpoint-missing` - no `Endpoint:` line, or one naming nothing. Write the name of the `models.toml` table this worker reaches; the file's whole point is which endpoint it reaches.
- `called-missing` - no `Called:` line, or one naming nothing. Write the one line on how to call it; a reader who cannot call it cannot use the observations filed here.
- `stamp-incomplete` - no `Stamp:` line, fewer than the four parts model, tools, boundary, gets, a part written without its key, an unknown key, a key twice, an empty part, a part still holding the template's placeholder, a part whose value is neither a value nor the words `as the harness defines, unchecked`, or all four parts written with those words. Write all four parts, copied from what the run was sent with. A worker the harness defines writes the parts the harness owns that way; a part written that way answers a question no run record has answered, so the model part names the model the `models.toml` table says the endpoint serves. The gate makes that last check only where the table can be read: a machine folder with no `models.toml` is checked for the shape of each stamp, not for facts that file would carry.
- `stamp-twice` - two `Stamp:` lines writing the same four parts. One configuration is one line; write a second line only for a configuration that differs in one of them.
- `probe-missing` - no `Probed:` line, or one without a `YYYY-MM-DD` date and `by run <id>`. Run a probe task and write its date and run id, naming the transcript where no run id exists, or `not yet` for a worker no run has tested.
- `endpoint-unknown` - the name on `Endpoint:` is not a table of the `models.toml` in the machine folder. Name a table that exists, or write it; a worker that reaches no endpoint cannot be reached from the machine's list. The check is made only where such a file is found.
- `standing-missing` - no `## Standing instructions` section, or the heading with nothing under it.
- `shared-left` - a `Shared:` line left in the file. The machine folder is the one home of these entries; delete the line, and move anything it pointed at into this file.
- `section-silent` - a class section with no entry and no `Unknown.` line.
- `entry-evidence` - an entry with no `Evidence:` line in the form `<k> of <n> runs; conditions: <text>; runs: <ids>`.
- `entry-action` - an entry with no `Lead action:` line, or one whose action is empty.
- `entry-confirmed` - an entry with no `Last confirmed:` line, or one lacking the date and the run id.
- `section-name` - a `## ` section whose name is not one of the four the pattern fixes, including a class section left out.
- `workers-missing` - the folder the gate was given holds no `workers` folder. The argument is a machine folder, the folder holding `workers` and `models.toml`, not a project folder and not a worker folder. Create the `workers` folder and the worker folder under it, following `author-delegate`; a machine folder with no workers folder is a machine filing nothing it learns.

Review's job:

- A count too small to lean on. `1 of 1 runs` passes the gate; the entries are counted beliefs, and reading a count against its conditions is the main agent's job, not the script's.
- A claim, a condition, or an action that a run record does not support. The gate checks that the lines are there and shaped; only the record shows whether they are true.
- A lesson about the *task* filed as an entry. It belongs in the next task file; an entry is a belief about this worker.
- A stamp written from memory. The four parts are copied from what the run was sent with: the instance config, the module's own names for its tools, the adapter's boundary, the model named in the endpoint's table.
- A second stamp line written to record the same run twice. It says what the first line said; the entry lines are where one run's evidence is added.
- A harness-defined worker described in its own file. The file names it and stops; its description, prompt and tools are the harness's to state, and the main agent already has them in its context.

## Related
- [models-format](../models-format/) - the machine's endpoint list the `Endpoint:` line names a table of; the name is the contract between the two files.
- [task-file-format](../task-file-format/) - the inner loop's file, one dispatch; a line about a past failure belongs here as an entry, never in a task file.
- [charter-format](../charter-format/) - the module charter that states a harness's first probe facts, so a probe only has to show the fourth.

## Coverage
`check_worker_file` is pointed at one machine folder - `~/.config/adhd` on this machine - and checks every `WORKER.md` in a folder directly under its `workers` folder. It reads nothing outside that folder: for each file the opening lines, the level-two headings outside fenced code blocks, the `### ` headings under each class section as that section's entries, and, for `endpoint-unknown`, the `models.toml` lying in the machine folder. A path that does not exist prints one `WARN machine-folder-missing` line and exits 0; a folder holding no `workers` folder fails with `workers-missing`; a machine folder holding no `models.toml` prints a `WARN` line and checks no endpoint name, because the models gate owns that file. It opens no transcript, reads no prose for truth, compares no stamp with a live configuration, and reads no other folder for a worker's entries.

## DONE means
- `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py "$HOME/.config/adhd"` exits 0, and
- `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py .agents/skills/dev-pattern/worker-file-format/assets/fixtures/legal` exits 0, and
- the diff shows none of the review-only Smells above.
