---
name: models-format
description: >
  What does a correct model list look like, the two TOML files of the machine
  folder that say which model endpoints a main agent can call, what each one is,
  what it costs, and where this machine serves it? Use when writing, editing or
  reviewing `models.toml` or `models.local.toml` in the machine folder (by default
  `~/.config/adhd`, a git clone every project on that machine reads) - an endpoint
  added, moved or retired, a price, context window or thinking flag updated after
  the deployment moves, a machine that starts serving an endpoint at its own
  address, a machine's table naming an endpoint the shared list does not name -
  and by the procedure that opens a worker folder, as the shape its rules about
  endpoint names write into.
metadata:
  category: dev-pattern
  version: "2"
  requires: ""
  gates: check_models
  applies-to: "~/.config/adhd/models.toml, ~/.config/adhd/models.local.toml"
---

# Models format

## When
Keeping the list a main agent reads before it chooses a model to dispatch. The list lives on the machine, not in a project, so every project on that machine reads one answer: the machine folder - by default `~/.config/adhd`, a git clone - holds `models.toml`, the endpoints and what each one is, and `models.local.toml`, what this machine serves each endpoint at and whether it can reach it. The tasks that land here: a table added when a deployment comes up, an address rewritten after the server moved, a price or a context window updated, a second machine reaching the same endpoint at its own address, a review of the list. This pattern fixes the table per endpoint, the four keys of the shared file and the three of the machine's own, the name an endpoint may be given, and the type of every value. Which endpoint to choose, and whether a window is big enough for a task, are the main agent's judgement, and the procedure that opens a worker folder is what writes into this shape.

## The way
**The machine folder holds two files.** `models.toml` is committed in the clone and reads the same on every machine; `models.local.toml` is that clone's own, is never committed, and is the file a fresh clone has no copy of. The shared file says what an endpoint is; the machine's file says what this machine does about it. A fact written in the wrong file is read as a promise by machines that were never given it, which is why which file carries a key is part of the shape, not a matter of taste.

```toml
# models.toml - one table per endpoint; its name is what a worker's `Endpoint:`
# line repeats.
[qwen-coder]
model_name = "Qwen3-Coder-480B"
context_tokens = 262144
thinking = true
cost = "self-hosted server: electricity only, no per-call price"
```

```toml
# models.local.toml - one table per endpoint of models.toml, carrying only the
# keys this machine knows.
[qwen-coder]
served_at = "http://127.0.0.1:8080/v1"
reachable = true
```

| File | Key | The question it answers | The value it takes |
|---|---|---|---|
| `models.toml` | `model_name` | Which model answers | The name the endpoint itself gives it, in quotes |
| `models.toml` | `context_tokens` | How much it can hold | The window in tokens, written as a number |
| `models.toml` | `thinking` | Whether it can be told to reason | `true` or `false` |
| `models.toml` | `cost` | What a call costs the owner | A line in plain words, in quotes |
| `models.local.toml` | `served_at` | Where this machine serves it | The address it answers on here, in quotes |
| `models.local.toml` | `model_name` | Which name this machine's server takes | The name, in quotes, only where it is not the shared one |
| `models.local.toml` | `reachable` | Whether this machine can reach it | `true` or `false` |

**An endpoint is a name, never an address.** Addresses move when the deployment moves, and every file that repeated the old one becomes a copy to keep true. The name is lowercase letters, digits and hyphens, because it is the key every other file joins on - a worker's `Endpoint:` line, a machine's own table - and a capital, a space or an underscore makes two names of one endpoint.

**An endpoint is one table in each file.** A second table of the same endpoint in one file is a duplicate, which TOML refuses. The pair, not the row, is the endpoint: the shared table states what it is, the machine's table states where and whether it answers. A machine with nothing to say about an endpoint writes no table - that is a machine with no facts about it, not a machine that does not serve it, and the shared list is what says which endpoints exist.

**The four keys of an endpoint, and its three of a machine, are the whole vocabulary.** A fifth key is a fact no project reads: the list carries what choosing a model needs, and what a worker has learned lives in the worker's own file. A machine's fact - an address, a name, reachability - written in the shared file is a promise every other machine is held to, and the next clone breaks it.

**Both files are written by hand.** A value that is wrong - a cost that moved, a window that is not the one the server runs - misleads one choice and is corrected once seen. A generator would cost a script and a gate for what is today a handful of endpoints; when there are enough to maintain by tool, that decision is reversed, in the blueprint that owns the machine folder.

Start from the templates, never from prose: [models.toml.tmpl](assets/models.toml.tmpl) and [models.local.toml.tmpl](assets/models.local.toml.tmpl). Each opens with where its copy goes and how to fill it, and the gate reads the copy, never the template.

## Smells
Caught by `check_models`, each as a FAIL line:

- `models-missing` - the machine folder has no `models.toml`. Write it from the template; a project that reads a list no file holds is reading its own guess, and the gate then reads no `models.local.toml` either.
- `models-parse` - a file that is not TOML, most often a table header closed by no bracket. Fix the line the FAIL line names; a file that fails to load yields an empty list, which reads as a machine with no endpoints.
- `endpoint-name` - a table named with capitals, spaces, underscores, dots or brackets. Rename it to lowercase letters, digits and hyphens, and rename the `Endpoint:` line of every worker naming the old one.
- `key-missing` - an endpoint table written without one of its four keys. Write it; a key left out is a question every reader answers for itself, and a missing `cost` is a budget nobody agreed to.
- `key-unknown` - a key outside the four of the shared file and the three of the machine's own. Drop it, or move what it says to the file that owns it; a key no rule reads teaches the next writer that the shape has room.
- `value-type` - a value of the wrong type, or an empty string: `context_tokens` quoted as text, `thinking` written as `1`, `cost` written as `""`. Write the value in the type the key takes; a number written as text is text every reader must parse before comparing, and an empty string states nothing.
- `local-orphan` - a table of the machine's file naming no endpoint of the shared list. Rename it to the endpoint it serves, or drop it; a note about an endpoint no project can call is a note nobody reads, and the endpoint it meant is left unserved.
- `local-empty` - a table of the machine's file with no key in it. Write what this machine serves there, or drop the table; a table with no key says the machine has an opinion and states none.

A machine with no machine folder is not a smell: the gate prints one `WARN machine-folder-missing` line and exits 0, because a machine that serves no endpoints is a machine whose projects still commit.

Review's job:

- A line that is true and useless. `cost = "cheap"` passes the gate; the words a budget is decided on are a price per million tokens, in and out.
- A file written from a memory of the deployment. The address, the window and the price are read off the server the endpoint runs on, not from the last line written.
- A machine's fact copied into the shared file. It reads as a promise every machine keeps, and it is the first line to go stale on the second one.
- A table kept after the endpoint is retired. The list is read as what can be called today; a table for an endpoint that no longer answers is a dispatch that fails at the first call.
- `reachable = true` written once and never tested. Reachability is a fact about today, and the machine that stops reaching an endpoint says so in its own file.

## Related
- [worker-file-format](../worker-file-format/) - the file of the worker that reaches an endpoint; the name on its `Endpoint:` line is a table name of `models.toml`.
- [task-file-format](../task-file-format/) - the file written per dispatch, once the choice this list supports has been made.

## Coverage
`check_models` is pointed at one path: the machine folder, by default `~/.config/adhd`. It reads `models.toml` in that folder, and `models.local.toml` when it is there - no tree walk, no other file, no address opened, so the same folder is checked from any project on the machine. A path that is not a folder prints one `WARN machine-folder-missing` line and exits 0: a machine may hold no folder, and its projects must still commit. It checks the shape a script can see - that each file loads as TOML, that each table is named as an endpoint is named, that each table carries the keys listed above and no others, and that each value has the type that key takes - and it judges no price, no window and no address.

## DONE means
- `python3 .agents/skills/dev-pattern/models-format/scripts/check_models.py ~/.config/adhd` exits 0, and
- the same command on a machine with no such folder prints the `WARN machine-folder-missing` line and exits 0, and
- the diff shows none of the review-only Smells above.
