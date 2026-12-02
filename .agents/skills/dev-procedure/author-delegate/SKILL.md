---
name: author-delegate
description: >
  Use when a model endpoint is added or changes, when a worker is added to the
  machine folder, or when a worker's stamp changed and it has to be probed
  again - the procedure for the machine folder ~/.config/adhd: write the
  endpoint row, open a worker folder whose record is in the pair format, run a
  probe task, write the probe into the record, and commit. Use when a new
  model server is wired in, a module that runs a model changes its tools, or
  the dispatch card says a worker is stale or not probed.
metadata:
  category: dev-procedure
  version: "4"
  requires: "sancheck-impl,models-format,worker-file-format"
  gates: "check_models,check_worker_file,generate_registry,review"
---

# Author delegate

## When
A model endpoint is added to what this machine can call, or one of its facts changes; a worker is new on this machine; or the stamp of a worker changed (the entry's `stamp` command prints another line than the record holds) and its pairs have to be confirmed again.

## Steps
1. **Decide whether it belongs in the machine folder.** The folder is for reaching a model other than the main agent's own, on this machine. A worker is a way of reaching an endpoint, not a feature: never open a worker for a new kind of task.
2. **Sanity check, before half.** Run the quick list of `sancheck-impl`.
3. **The endpoint row.** Open `~/.config/adhd/models.toml` and its local file. When the endpoint is not there, add one table as [models-format](../../dev-pattern/models-format/SKILL.md) says: the model's name, its context, whether it thinks, what it costs, and the address in the local file. When it is there, correct the one fact that changed.
4. **The worker folder.** One folder per way of reaching the endpoint, under `~/.config/adhd/workers/<name>/`. Copy `worker-file-format`'s template to `WORKER.md` and write its five opening lines: the name, which is the folder's name; the endpoint, exactly as its table is named; how it is called, in one line; the stamp; and the probe.
   - For a worker the module `m_agent_worker` runs, the stamp is the line `modules/_entries/e_agent_worker.py stamp` prints, copied whole.
   - For a worker the harness defines, the model is the endpoint's model name and the other three parts read `as the harness defines, unchecked`.
   - The probe line reads `not yet` until step 7.
5. **The four sections.** `## Route facts` holds facts of the way the worker is reached that are not behaviour, or `- none recorded.`. `## Ready for` holds one line per task type, each `untested` until a run of that type has been reviewed. `## Trusted to report` and `## Pairs` each hold `- none yet.` A new record is written from [worker-file-format](../../dev-pattern/worker-file-format/SKILL.md), never from a description of the worker.
6. **Write nothing the harness says.** A worker the harness defines is named by name and stops. Read the file back and delete any sentence that repeats the harness's description, prompt or tools of an agent.
7. **Probe.** When the worker is new or its stamp changed, dispatch one small real task of each type you will give it, as [implement-by-subagent](../implement-by-subagent/SKILL.md) says. A boundary is shown only by an attempt asked for in so many words: one probe step tries something the brief says is refused, and the record keeps the refusal it quotes. Then write into the record: the probe line with the date and the run id; every pair that was `fixed` back to `open`, because a stamp change reopens every fixed pair; a `prevented` pair stays as it is, unless its counter was undone; each `Ready for` line to match the pairs that are open; and a pair for anything the probe showed twice.
8. **Commit the machine folder.** It is its own git repository: commit the record with the run ids it rests on, and push, so the next machine starts from it.
9. **Gates.** Run `python3 .agents/skills/dev-pattern/models-format/scripts/check_models.py ~/.config/adhd` and `python3 .agents/skills/dev-pattern/worker-file-format/scripts/check_worker_file.py ~/.config/adhd`, and `modules/_entries/e_agent_worker.py card --worker <name>` for a worker the module runs. Cite the output. Read the record back with only its own content.

## Edge cases
- A worker is removed from the harness, or a module stops running it: delete its folder in the same change.
- An endpoint moves to another address: correct the local file; no record changes, because the stamp names the model and not the address.
- The same model is reached two ways: two workers. What differs is the stamp and what is sent before the task; an entry that changes its tools (`TOOL_SET`) changes the stamp of every worker it runs.
- The card says `ready: no`: that is a record with an open pair, not a fault in the file. The pair is closed by a later run under the same obstacle that drew an acceptable response, or deleted when a tool now blocks the obstacle.
- A value that belongs in none of the three closed lists (`check_worker_file.py --enums`) is a change to the framework: propose it to the user, never write it into a record.
- A machine with no `~/.config/adhd` folder: the gates print a warning and check nothing there; nothing is dispatched from that machine until the folder is cloned.

## DONE means
- `check_models.py ~/.config/adhd` and `check_worker_file.py ~/.config/adhd` exit 0 (output cited), and
- the card of a worker the module runs prints `probed: yes`, and
- the machine folder is committed and pushed, and
- the record repeats nothing the harness says about the worker.
