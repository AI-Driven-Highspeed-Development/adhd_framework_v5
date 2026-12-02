---
name: task-file-format
description: >
  What does a correct task file look like, the one file a main agent hands a
  subagent so it knows everything the task depends on? Use when writing,
  editing or reviewing any *.task.md - a dispatch brief copied from this
  pattern's template, a task file that failed `check_task_file`, a dispatch
  where the subagent said it was never told something - and by the
  procedure that dispatches a task file to a subagent, as the shape its
  rule about the task file points to.
metadata:
  category: dev-pattern
  version: "3"
  requires: ""
  gates: check_task_file
  applies-to: "**/*.task.md"
---

# Task file format

## When
Writing the brief for one dispatch of one subagent, editing a brief that is already in use, or reviewing a dispatch that went wrong: the subagent asked for information nobody sent it, edited a file it should not have touched, ran a check nobody named, reported a result that answers a different question, or quietly chose between two statements that cannot both be true. The file that carries all of that is the task file, a Markdown file named `<task-name>.task.md`. This pattern fixes the type a task file declares on its first line, the slots that type owns, the order they sit in, the sentences that type carries word for word, and that every path the file names resolves on disk. What each slot says, and whether it is clear, is the main agent's judgement and stays with review; the sequence of steps that produces the file is the procedure that dispatches work to a subagent, written alongside this pattern.

## The way
A task file is one Markdown file. It opens with three lines, in this order and nothing between them:

```markdown
# Task (code edit): Add the colour-blind palette to the chart legend
Repository: /home/dev/work/publicrepo
Worker: qwen-agent-worker
```

The three lines answer the three questions a worker asks before it reads anything else: what kind of task is this, where does it happen, and who am I. The type comes first because it decides the rest of the file: a brief that opens with the change and names its type further down is a brief whose slots were chosen by the writer's mood, not by the work.

`Repository:` takes the absolute path of the checkout the subagent works in; every path the file names is read against that directory, so a relative pointer is a pointer into the checkout, not into the folder holding the task file. The one exception is the value `.`, which means the folder that holds the task file; a fixture uses it to point at files beside itself, and a real dispatch has no reason to. `Worker:` takes the name of the worker folder in the machine folder, and it is what the dispatch card is read from; whether a folder of that name exists is the entry's question when it dispatches.

**The three types, and the slots each one owns.** A type is a kind of work, not a size: `code edit` changes code in the checkout and is judged by a check, `understanding` answers a read-only question whose claims point at files and lines, `review` judges one finished artifact against the requirements it was built to meet. Each type carries its own slots, as level-two headings, in the order written here:

| Type | Slots, in order |
|---|---|
| `code edit` | What you are and may touch · The change and why · Where the truth is · Design latitude and boundaries · Done means · When blocked · What to send back |
| `understanding` | What you are and may touch · The question and why · Where the truth is · Out of scope · What to send back |
| `review` | What you are and may touch · The artifact and its requirements · What to send back |

The order is the point of the shape: a subagent reads what it may touch before it reads what to change, so a file that answers the change first is a file whose boundary gets read after the edits have started. A slot that belongs to another type is not a free extra: `Out of scope` in a code edit stands in place of the design latitude that a code edit exists to grant, and the file that adds it was written from the wrong template.

**The fixed sentences.** Each type carries sentences that are not the writer's to phrase, and the gate reads them word for word in the slot that holds them:

| Type | Slot | The sentence |
|---|---|---|
| `code edit` | When blocked | `If the check cannot pass without a change this task did not ask for, or two requirements contradict each other, call report_problem with both quoted, and stop. Never resolve a contradiction yourself.` |
| `code edit` | Done means | `Nothing else changes:` and then what must stay true besides the check. |
| `code edit` | What to send back | `Any requirement you did not meet, named.` |
| `understanding` | What you are and may touch | `You are read-only: you cannot edit, write or run anything.` |
| `understanding` | What to send back | `Every claim carries a file and a line; anything you could not confirm is named.` |
| `review` | What you are and may touch | `You are read-only: you cannot edit, write or run anything.` |
| `review` | What to send back | `Verdict first, then each finding with a file and a line and the requirement it breaks, quoted.` |

These sentences are the run history written into the shape. A worker that meets a contradiction between the check and the brief fixes the check, because nothing in the file told it that the contradiction is not its to resolve; the conflict rule is the one sentence that stops that, so it is a fixed sentence and not a suggestion. The same holds for the read-only line, for the file-and-line rule, and for naming a requirement you did not meet: each is the shape of a real failure, and a paraphrase of one is a sentence the next reader cannot trust to mean it.

Start from the template for the type, never from prose, and copy it into the folder that holds the task: [assets/templates/code-edit.task.md.tmpl](assets/templates/code-edit.task.md.tmpl), [assets/templates/understanding.task.md.tmpl](assets/templates/understanding.task.md.tmpl), [assets/templates/review.task.md.tmpl](assets/templates/review.task.md.tmpl). Each template holds exactly its type's slots in order and its fixed sentences already written, so a filled copy cannot be missing one; replace every `__PLACEHOLDER__` with prose, and delete the guidance text and the comment header.

A pointer is a code span holding a path, written as the path alone so a reader can open it. A trailing `:line` or `#section` is allowed and ignored when the gate checks the file exists. A slot that lists documents by name, not by path, leaves the subagent to guess where they live; a path named in one slot is a path the gate checks in every slot, and a document named by title alone is a document nobody can open.

```markdown
## Where the truth is
`modules/m_chart/tests/test_legend.py` - the assertions that decide the change is right.
`project/specs/legend-palette.md` - the config key the palette lives under, and the default order.
`modules/m_chart/AGENTS.md` - the rule that a colour list is config, never code.
```

## Smells
Caught by `check_task_file`, each as a FAIL line:

- `type-missing` - line one is not `# Task (<type>): <name>`, most often the old title with the type left out. Say the type; the slots that follow are chosen from it.
- `type-unknown` - the type named is not one of the three. A fourth type is a change to this pattern, its template and its gate, not a word added to one file.
- `repository-missing` - no `Repository:` line, an empty one, one still holding the template placeholder, a path that is a file rather than a directory, or a directory that does not exist.
- `worker-missing` - no `Worker:` line, an empty one, or one still holding the template placeholder. Name the worker folder the dispatch belongs to; the card the main agent reads is written from it.
- `slot-missing` - one of the type's slot headings is absent, most often the last two: what to do when blocked, and what to send back. The gate reports it against the last slot that is present, the line a reader would add the missing heading after, so a file missing several slots reports each of them.
- `slot-order` - the headings sit in another order, usually the change moved above the boundary because the change is the interesting half.
- `slot-unknown` - a level-two heading that is not a slot of the named type: a section invented for this one task, or a slot carried over from another type's template.
- `slot-empty` - a heading with nothing under it, the shape copied and the slot left as an invitation.
- `fixed-sentence` - a sentence the type fixes is missing from the slot that holds it, the cheapest way to send a worker who will resolve a contradiction itself. Write the sentence; the reason names the slot.
- `pointer-missing` - a code span in the file that reads as a path and is not a file under the repository, the cheapest way to fail a subagent.
- `placeholder` - a `__PLACEHOLDER__` left in the copy.

Review's job:

- A slot that is filled and wrong: a `Done means` whose check nobody can run, a `When blocked` that means "push through" in other words, a pointer that exists and names the wrong section.
- A task file whose type names the work the writer expected rather than the work asked for, so that a question is briefed as a code edit and the subagent edits files to find an answer.
- A fixed sentence that sits in the right slot and says nothing because the slots around it contradict it: the gate sees the words, and only a reader sees whether the brief means them.
- A task file that carries a lesson from an earlier failed run as a prohibition. A lesson about the subagent belongs in the worker file, and the procedure that dispatches work to a subagent is the place that rule is written.
- The boundary too tight to do the work, and the size of the task: both are judgements about one subagent, and the gate sees only the shape.

## Related
- [worker-file-format](../worker-file-format/) - the record of the worker a task file names; what a run showed about the worker goes there, never into a task file.
- [charter-format](../charter-format/) - the charter a `Where the truth is` pointer names when the change has to obey a project's rules.
- [blueprint-format](../blueprint-format/) - the spec folder a pointer names when the change is designed work.

## Coverage
`check_task_file` checks every `*.task.md` under the path it is given: pointed at a file, that file; pointed at a directory, every task file below it. It skips any path containing `assets/fixtures` or `project/playground`, the trees the constitution exempts, and checks a fixture tree when pointed at one directly. It reads the first line, the `Repository:` and `Worker:` lines, the level-two headings outside fenced code blocks, and the code spans outside fenced code blocks. It checks the type on line one against the three types, the slots of that type, their order, and that each has text; it reads the fixed sentences of the type word for word in the slot that holds each one, with line breaks ignored; it checks that the `Worker:` line is present and not a placeholder, and leaves whether such a worker exists to the entry, which reads the machine folder when it dispatches; it checks that every code span that reads as a path - it holds a slash, or ends in a known file extension, with no whitespace, after any `:line` and `#fragment` is stripped - resolves under the repository; and it checks that no template placeholder is left outside code. It opens no file it points at, reads no prose, and never runs the check a task file names.

## DONE means
- `python3 .agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py <the folder holding the task file>` exits 0, and
- `python3 .agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py .` exits 0, and
- the diff shows none of the review-only Smells above.
