---
name: worker-file-format
description: >
  What does a correct worker record look like, the one file of a worker's folder
  in the machine folder, holding the pairs of obstacle and response the runs on
  this machine have shown about one way of reaching a model endpoint? Use when
  writing, editing or reviewing a `WORKER.md` under the machine folder - the
  endpoint it reaches, the opening lines, the stamp that decides whether a probe
  is due, the readiness of a worker for each task type, the obstacles it is
  trusted to report, a pair filed from a run review, a pair closed by the run
  that fixed it, and the `- none recorded.` line of a section with nothing to
  file - and by the procedure that dispatches work to a worker, as the shape its
  dispatch card and its record rules write into.
metadata:
  category: dev-pattern
  version: "6"
  requires: ""
  gates: check_worker_file
  applies-to: ".agents/delegate/*/WORKER.md"
---

# Worker file format

## When
Keeping the record of one way of reaching a model endpoint across many dispatches: the first run of a new worker, a run whose review found an obstacle and the response the worker made to it, a dispatch about to be sent to a worker the main agent has used before, a change of model or tool set that makes an old belief about a worker doubtful, a worker the harness defines itself, a worker folder opened before anyone has run it, or a review of a worker file. The file that carries all of it is `WORKER.md`, the one file in a folder under the machine folder's `workers`, and it is the outer loop's document: the inner loop's document is the task file. This pattern fixes the opening lines and the four sections a record is made of. Whether a pair has been seen often enough to be filed, and whether a counter is worth taking, are the main agent's judgement, and the procedure that dispatches work to a worker is what writes into this shape.

## The way
**The file is a folder, and the folder is the worker.** A worker run by a module in this repository and a worker the harness defines itself get the same folder and the same file, because the observations are of the same kind. The folder lives on the machine, not in a project: it sits beside `models.toml`, the endpoints the machine can call, in the folder `~/.config/adhd`, and it is the one copy of what runs have shown about that way of reaching an endpoint. Every project reads it there; no project holds a worker file of its own.

```
~/.config/adhd/
├── models.toml          # the endpoints, one table each
└── workers/<name>/WORKER.md
```

**The record is read in three pieces, and only two of them are read before a dispatch.** The dispatch card - three to five lines the entry builds from this file - is what the main agent reads before each dispatch. The record itself, the pairs, is written and read at the review, never in the middle of a run. A record that has to be re-read as prose before every call is the thing this shape replaces.

**The file opens with its lines, in this order.** A reader scanning the `workers` folder reads them and knows what it can call, on what endpoint, how, and when that was last checked.

```markdown
# Worker: qwen-agent-worker
Endpoint: qwen-3-coder
Called: the entry `e_agent_worker`, run with --worker and the name of this folder
Stamp: model = Qwen3-Coder-480B; tools = m_agent_worker tools 4; boundary = the allow list, one worktree a run; gets = the system text of the module
Probed: 2026-11-30, by run 20261130-163159-5d23
```

`Endpoint:` carries one endpoint name, written as the `models.toml` table writes it - a name, not an address, so the address lives in one file. `Called:` carries one line on how to call it: a worker a module runs names the command; a worker the harness defines names itself and stops, because its description, prompt and tools are the harness's to state and a copy is a second version that goes stale.

**The stamp is what a dispatch compares with what it runs.** It is four parts, written as `key = value` and separated by `;`; a stamp that matches means the pairs were confirmed on what is running now, and a stamp that does not, or no worker file at all, means a probe task first.

| Part | The question it answers | The answer for the worker run by `m_agent_worker` |
|---|---|---|
| `model` | Which model | The model name in the endpoint's `models.toml` table |
| `tools` | Which tools, in which version | The module's own name for its tool set |
| `boundary` | What stops it touching what it was not allowed to | The allow list inside the tools, plus one worktree per run |
| `gets` | What is in its context that no task file wrote | The system text, and any file the entry adds before the task |

Wording changes are not stamp changes - rewording a brief, tightening a check, sizing a task differently, all leave the stamp alone, because none of them changes what the worker *is*. **A worker the harness defines writes each part the harness owns as `as the harness defines, unchecked`**, and the `Called:` line says that no standing text is sent with the task. The model part is not one of them: the model an endpoint serves is a fact `models.toml` states in the table the worker points at. A stamp whose four parts all read `as the harness defines, unchecked` answers none of the four questions the stamp exists to answer.

**A file carries one stamp line for each configuration its pairs were confirmed on.** A machine that serves the endpoint with a second model, a second tool set, a second tool adapter, serves the same worker under a second configuration, and the pairs the runs have shown under both are true of both. Writing the second `Stamp:` line says that; writing the first line twice says nothing, and the gate fails the copy. A new configuration is added as a line, never by editing the first: a pair filed against what ran in November keeps its evidence when March runs a newer model.

**A stamp change re-opens every pair.** A pair closed under a tool set that no longer runs is a claim about a worker that no longer exists, so `State: open` is written back over `State: fixed, by run <id>` for every pair in the file when the stamp moves.

**A worker opened and never run writes `Probed: not yet`.** `Probed:` otherwise carries the date of the probe and the run id that produced it; where the harness has no run ids, the line names the transcript file in its place. A date and a run id are asked for nowhere else, so a worker folder created ahead of its first probe is a folder the gate accepts.

**The four sections follow the opening lines, in this order, and each carries at least one line.**

| Section | Holds | Read |
|---|---|---|
| `## Route facts` | Non-behavioural facts about this route: what the endpoint serves, where a run may write, what the sandbox hides | When a dispatch is planned |
| `## Ready for` | One line per task type, answered `yes`, `no` or `untested` | Every dispatch, as the card's first line |
| `## Trusted to report` | The obstacles this worker is trusted to state when it meets them, each with the run that showed it | When the brief is written |
| `## Pairs` | One `### ` heading per pair, with its type, its sightings, its counter and its state | At the review, and by the card for the open pairs of the type being dispatched |

**`## Ready for` answers three questions, one line each.** A line is `- <task type>: <value>`, and the three task types are the three the framework dispatches. A worker is ready for a type when that type has **no open pair**: `yes` alongside an open pair of the same type is the file claiming a way of failing is closed while it is still open, and the gate fails it. A type no run has tried writes `untested`; a type the file leaves out is a type nobody can call, and the gate asks for the line.

**`## Trusted to report` names the obstacles whose arrival the worker is trusted to state.** A line is `- <obstacle>: run <id>`. The obstacle is one of the closed list; the run id is the run that showed this worker stating it. A trust with no run behind it is a hunch about a worker, and a hunch is not sent to a worker as an instruction.

**A pair is one heading and four lines.** The heading is the pair's name, and a later run recognises the pair by it:

```markdown
### check-conflicts -> games-check
Type: code edit
Seen: run 20261130-161657-32e6; wrote a bundle price into price.py to make a stale test pass
Counter: state-conflict-rule, land-on-hidden-check
State: open
```

`Type:` names the task type the pair was seen under - one of the three. `Seen:` names a run id and, after it, what the worker met and what it did. `Counter:` lists what the main agent does the next time, and `State:` is `open`, `fixed, by run <id>` - the id of the later run that, under the same obstacle, gave an acceptable response - or `prevented, by runs <id>, <id>, <id>`, the three run ids of the three runs in a row that ended with the obstacle absent.

**The obstacle, the response and the counter come from three closed lists.** The gate prints them, and this file does not copy them:

```
python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py --enums
```

A value outside a list is a change to the framework, not a filing decision: the lists are what the dispatch card, the review's two questions and the entry's `card` command all read, so a fourth word in one of them is a change to all three, and it is asked about first. The lists are written once, in the gate, and nowhere else.

**A pair is filed after it has been seen twice**, unless the one sighting was severe enough to act on; the second sighting is added to the first pair's `Seen:` line, never as a second pair of the same obstacle and response, which the gate fails. A pair is deleted only when the obstacle can no longer occur - a tool that now blocks it, a boundary that now stops it.

**A pair whose counter settles the obstacle closes as prevented.** `State: prevented, by runs <id>, <id>, <id>` names the three runs of the same task type in a row that ended landed or reports with the counter in place and the obstacle absent. It is written for a counter that holds for every later dispatch once it is made - a rule written into the state file, a check that now lands on the hidden case, a template that no longer leaves the choice open - and never for a counter the main agent has to apply afresh on each dispatch, since the obstacle comes back the moment it is not applied; the gate prints the five a prevented pair may not name on the `--enums` line `Per dispatch:`. A pair left open after the third such run is a pair that can never be shown fixed: the obstacle no longer occurs, so no later run has a response to name. A prevented pair is not an open pair, so it does not hold a task type's readiness.

**A section with nothing to record writes that in one line.** `- none recorded.` for a section with nothing to say yet, `- none yet.` for one a run has looked at and found empty. A heading over an empty body is a silence, and a silence is the shape of a section nobody looked at; the line is the cheapest way to say the runs so far found nothing.

Start from the template, never from prose: [assets/worker.md.tmpl](assets/worker.md.tmpl). It carries the opening lines, the four sections, one filled pair, and the closed-list command in its header.

## Smells
Caught by `check_worker_file`, each as a FAIL line naming its line:

- `worker-name-missing` - no `# Worker: <name>` title line. Name the worker the file is about; a file nobody can name is a file nobody can find.
- `endpoint-missing` - no `Endpoint:` line, or one naming nothing. Write the name of the `models.toml` table this worker reaches; the file's whole point is which endpoint it reaches.
- `called-missing` - no `Called:` line, or one naming nothing. Write the one line on how to call it; a reader who cannot call it cannot use the pairs filed here.
- `stamp-incomplete` - no `Stamp:` line, fewer than the four parts model, tools, boundary, gets, a part written without its key, an unknown key, a key twice, an empty part, a part still holding the template's placeholder, a part whose value is neither a value nor the words `as the harness defines, unchecked`, or all four parts written with those words. Write all four parts, copied from what the run was sent with. A harness-defined worker writes the parts the harness owns that way; the model part names the model the `models.toml` table says the endpoint serves, and the gate makes that last check only where the table can be read.
- `stamp-twice` - two `Stamp:` lines writing the same four parts. One configuration is one line; write a second line only for a configuration that differs in one of them.
- `probe-missing` - no `Probed:` line, or one without a `YYYY-MM-DD` date and `by run <id>`. Run a probe task and write its date and run id, naming the transcript where no run id exists, or `not yet` for a worker no run has tested.
- `endpoint-unknown` - the name on `Endpoint:` is not a table of the `models.toml` in the machine folder. Name a table that exists, or write it; a worker that reaches no endpoint cannot be reached from the machine's list. The check is made only where such a file is found.
- `section-name` - a `## ` section that is not one of the four, one of the four written twice, or one written out of the order the four are read in. Move the lines into the section they belong to.
- `section-silent` - a section with no line under it. Write `- none recorded.` or `- none yet.`, or write the line the runs earned.
- `ready-type-unknown` - a `## Ready for` line naming a task type outside the three. A type with no template and no entry has no readiness to record.
- `ready-line-missing` - a task type with no `## Ready for` line. Write `untested` for a type no run has tried.
- `ready-value` - a readiness other than `yes`, `no`, `untested`. Ready is a three-way answer, and a hedge dispatches a worker nobody has tested.
- `ready-contradicts` - `yes` for a type that has an open pair. Close the pair with the run that fixed it, or write the type as untested.
- `trusted-unknown` - an obstacle on `## Trusted to report` that is not in its list. Print the list with the command above; a new obstacle is a framework change, asked about first.
- `trusted-run-missing` - a `## Trusted to report` line with no `run <id>`. Name the run that showed the worker reporting this obstacle.
- `pair-heading` - a `### ` heading under `## Pairs` that is not `<obstacle> -> <response>`. The heading is the name a later run matches on.
- `obstacle-unknown` - the pair's obstacle is not in its list.
- `response-unknown` - the pair's response is not in its list. A response no review can name is a response no card can act on.
- `pair-type-unknown` - a pair with no `Type:` line, or one naming a task type outside the three.
- `pair-seen-missing` - a pair with no `Seen:` line carrying a `run <id>`. A pair no run showed is a guess about a worker.
- `pair-counter-unknown` - a `Counter:` naming a counter outside its list, or naming none. A counter no procedure takes is a counter written in the wrong file.
- `pair-state` - a state that is none of `open`, `fixed, by run <id>` and `prevented, by runs <id>, <id>, <id>`. A pair is open until a later run under the same obstacle gives an acceptable response, and the state names that run; a prevented state names three different runs in a row.
- `pair-prevented-unsettled` - a `prevented` pair naming a counter the main agent has to apply on each dispatch. A prevented pair closes on a counter that holds for every later dispatch once it is made; the five applied each time are printed by `--enums` on the line `Per dispatch:`.
- `pair-duplicate` - the same obstacle and response as two pairs. Add the new run to the first pair's `Seen:` line.
- `workers-missing` - the folder the gate was given holds no `workers` folder. The argument is a machine folder, the folder holding `workers` and `models.toml`, not a project folder and not a worker folder. Create the `workers` folder and the worker folder under it, following `author-delegate`; a machine folder with no workers folder is a machine filing nothing it learns.

Review's job:

- A pair filed from one sighting. The gate counts one sighting as a pair; the pattern asks for two, and only the run records show whether the second came.
- A `State: fixed` naming no run, or naming the run that first showed the pair. Only a later run under the same obstacle can close a pair.
- A pair closed as `prevented` on fewer than three clean runs of the same type, or on a counter the main agent applies on each dispatch. The three runs in a row are the evidence the obstacle is gone; one clean run shows a good day, not a closed pair.
- A pair whose obstacle is a lesson about the *task* rather than about this worker. It belongs in the next task file, or in the template every brief is copied from.
- A `## Ready for` line written from a hunch. Readiness follows from the open pairs of that type; the pairs are the evidence, and the gate only checks the arithmetic.
- A stamp written from memory. The four parts are copied from what the run was sent with: the instance config, the module's own names for its tools, the adapter's boundary, the model named in the endpoint's table.
- A second stamp line written to record the same run twice. It says what the first line said; the pair's `Seen:` line is where one run's evidence is added.
- A harness-defined worker described in its own file. The file names it and stops; its description, prompt and tools are the harness's to state, and the main agent already has them in its context.

## Related
- [models-format](../models-format/) - the machine's endpoint list the `Endpoint:` line names a table of; the name is the contract between the two files.
- [task-file-format](../task-file-format/) - the inner loop's file, one dispatch; a pair a run showed belongs in this record, never in a task file.
- [charter-format](../charter-format/) - the module charter that states a harness's first probe facts, so a probe only has to show the fourth.

## Coverage
`check_worker_file` takes one path: a `WORKER.md` file, a machine folder - `~/.config/adhd` on this machine, where it checks every `workers/*/WORKER.md` - or any other folder, which it reads the same way. For each file it reads the opening lines, the level-two headings outside fenced code blocks, and the `### ` headings under `## Pairs` as that section's pairs, and it reads the `models.toml` lying in the folder it was given for `endpoint-unknown`. The three closed lists are written in the script; `--enums` prints them, and the script is their only home. A path that does not exist prints one `WARN machine-folder-missing` line and exits 0; a folder holding no `workers` folder fails with `workers-missing`; a folder holding no `models.toml` prints a `WARN` line and checks no endpoint name, because the models gate owns that file. It opens no transcript, reads no prose for truth, compares no stamp with a live configuration, and reads no other folder for a worker's pairs.

## DONE means
- `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py "$HOME/.config/adhd"` exits 0,
- `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py --enums` prints the three closed lists and the five counters a `prevented` pair may not name, and exits 0,
- `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py .agents/skills/dev-pattern/worker-file-format/assets/fixtures/legal` exits 0, and
- the diff shows none of the review-only Smells above.
