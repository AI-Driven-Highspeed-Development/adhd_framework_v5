---
name: author-delegate
description: >
  Use when a model endpoint is added, changes, or a new way of calling one is
  wanted - the procedure for the machine folder: add or correct an endpoint in
  ~/.config/adhd/models.toml, say what this machine serves it at in
  models.local.toml, open a folder for a worker with its WORKER.md, keep what
  the harness already says out of it, and run the two gates. Use when a new
  model server is wired in, a harness defines a new subagent worth notes about,
  a module that runs a model gets an entry, a new machine is set up, or a stamp
  changed and the worker has to be probed again.
metadata:
  category: dev-procedure
  version: "3"
  requires: "sancheck-impl,models-format,worker-file-format"
  gates: "check_models,check_worker_file,review"
---

# Author delegate

## When
A model endpoint is added to what a machine can call or one of its facts changes; a way of calling an endpoint is new, whether a module runs it or the harness defines it; a new machine needs the folder; or no stamp line of a worker equals what this machine runs, so its entries have to be confirmed again.

## Steps
1. **Decide whether it belongs in the folder.** The folder is for reaching a model other than the main agent's own. Nothing enters it about a worker the main agent cannot call.
2. **Sanity check, before half.** Run the quick list of `sancheck-impl`.
3. **The endpoint.** Open `~/.config/adhd/models.toml`. When the endpoint is not there, add one table from the template of `models-format`: its name, the model name, its context, whether it thinks and what it costs. When it is there, correct the one fact that changed. Then open `models.local.toml` beside it and write what is true on this machine: `served_at`, the `model_name` it actually serves when that differs, and `reachable = false` when the machine cannot reach it. A prompt, a tool list or a description of an agent never enters either file.
4. **The worker folder.** One folder per way of reaching the endpoint, under `workers/` and named for the worker. Copy `worker-file-format`'s template to `workers/<name>/WORKER.md` and write its opening lines:
   - the name;
   - the endpoint, exactly as its table names it;
   - how it is called, in one line: the entry of the module for a worker a module runs, or the name of the harness's own agent for one the harness defines;
   - the stamp: one line holding the four parts as the module prints them for a worker a module runs, or, for a worker the harness defines, the model name from the endpoint's table and `as the harness defines, unchecked` for each of the other three;
   - the probe: `not yet` until a run has been reviewed, then its date and the record of the run.
   Under them the standing instructions, which say what is sent before a task and by whom, and the three classes of entries, each starting `Unknown.`.
5. **Commit the folder.** Commit `models.toml` and the worker's file, never `models.local.toml`, and push, so that another machine reads the same thing after it pulls.
6. **Write nothing the harness says.** Read the file back and delete any sentence that repeats the harness's description, prompt or tools of an agent. The main agent already holds the harness's version; a second one goes stale.
7. **Run a probe when the worker is new, or when no stamp line of its file equals what this machine runs.** Follow `implement-by-subagent`: a small real task, the four facts written into the file, the first entries from its run review, and a new stamp line when the run confirmed them on a configuration the file did not hold. A file left at `not yet` is honest and allowed; a file with entries and no run behind them is not.
8. **Gates.** Run `check_models.py` and `check_worker_file.py` on the machine folder and cite the output. Read the file back with only its own content, as `sancheck-impl` requires.

## Edge cases
- A worker is removed from the harness or a module stops running it: delete its folder in the same change.
- An endpoint moves to another address on this machine: correct `models.local.toml` only; nothing is committed and no worker file changes, because the stamp names the model and not the address.
- The same model is reached two ways: two folders, one endpoint. What differs is the stamp and what is sent before the task; what the model is like is the same, and an entry true of both belongs to each with its own count.
- Another machine serves another version of one model: a probe there adds a stamp line to the worker's file; the first machine's line stays, and each entry says under which conditions it held.
- A lesson about a harness-defined worker belongs in its prompt, which this folder does not own: write the entry with the main agent's action that covers it by hand, and say that the harness's definition is the place a real fix would go.
- A machine with no folder: clone the folder to `~/.config/adhd/`, write its `models.local.toml`, and the two gates stop warning.

## DONE means
- `check_models.py` and `check_worker_file.py` exit 0 on the machine folder (output cited), and
- `models.local.toml` is not committed, and
- the file repeats nothing the harness says about the worker, and
- the file was read back with only its own content.
