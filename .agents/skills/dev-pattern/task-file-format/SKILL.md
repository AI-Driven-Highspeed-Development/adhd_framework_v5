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
  version: "1"
  requires: ""
  gates: check_task_file
  applies-to: "**/*.task.md"
---

# Task file format

## When
Writing the brief for one dispatch of one subagent, editing a brief that is already in use, or reviewing a dispatch that went wrong: the subagent asked for information nobody sent it, edited a file it should not have touched, ran a check nobody named, or reported a result that answers a different question. The file that carries all of that is the task file, a Markdown file named `<task-name>.task.md`. This pattern fixes the slots it must hold, the order they sit in, and that every pointer in the third slot resolves on disk. What each slot says, and whether it is clear, is the main agent's judgement and stays with review; the sequence of steps that produces it is the procedure that dispatches work to a subagent, written alongside this pattern.

## The way
A task file is one Markdown file. It opens with a title line `# Task: <name>`, then one line naming the checkout the subagent works in, then the seven slots as level-two headings in this order, each with text under it:

| Slot | Heading | Holds |
|---|---|---|
| 1 | `## What you are and may touch` | Who the subagent works for, what it may read, what it may edit, what to do when a read or an edit is refused |
| 2 | `## The change and why` | The change asked for, and the situation in the code today that makes it wanted |
| 3 | `## Where the truth is` | An ordered list: the tests that define done first, then the spec, the charter and the code to read, each as a path and what to look for in it |
| 4 | `## Design latitude and boundaries` | What the subagent decides for itself, what is out of scope, the files it edits only, and when it pays to name one sibling to copy or one skeleton to fill |
| 5 | `## Done means` | A narrow check that fails today, the wider suite after it, and who runs each |
| 6 | `## When blocked` | What to do when the task cannot be done honestly |
| 7 | `## What to send back` | The shape of the final message, including what to do with an API it relied on but could not confirm |

The order is the point of the shape: a subagent reads what it may touch before it reads what to change, so a file that answers the change first is a file whose boundary gets read after the edits have started.

Start from the template, never from prose: [assets/task.md.tmpl](assets/task.md.tmpl). Copy it into the folder that holds the task, replace each guidance placeholder with prose, and delete the comment. The template holds exactly the seven headings in this order, so a filled copy cannot be missing one.

`Repository:` takes the absolute path of the checkout the subagent works in. Every path in the third slot is checked against that directory, so a relative pointer is a pointer to a file in the checkout, not to a file beside the task file. The single exception is the value `.`, which means the folder that holds the task file; a fixture uses it to point at files beside itself, and a real dispatch has no reason to.

```markdown
# Task: Add the colour-blind palette to the chart legend
Repository: /home/dev/work/publicrepo

## Where the truth is
`modules/m_chart/tests/test_legend.py` - the assertions that decide the change is right.
`project/specs/legend-palette.md` - the config key the palette lives under, and the default order.
`modules/m_chart/AGENTS.md` - the rule that a colour list is config, never code.
```

A pointer is a code span holding a path, written as the path alone so a reader can open it. A trailing `:line` or `#section` is allowed and ignored when the gate checks the file exists. A slot that lists documents by name, not by path, leaves the subagent to guess where they live; the third slot is the only place paths are checked, and a path named in another slot is a path no gate sees.

## Smells
Caught by `check_task_file`, each as a FAIL line:

- `repository-missing` - no `Repository:` line, an empty one, one still holding the template placeholder, a path that is a file rather than a directory, or a directory that does not exist.
- `slot-missing` - one of the seven headings is absent, most often the last two: what to do when blocked, and what to send back. The gate reports it against the last slot that is present, the line a reader would add the missing heading after, so a file missing several slots reports each of them.
- `slot-order` - the headings sit in another order, usually the change moved above the boundary because the change is the interesting half.
- `slot-empty` - a heading with nothing under it, the shape copied and the slot left as an invitation.
- `pointer-missing` - a path in the third slot that is not a file under the repository, the cheapest way to fail a subagent.
- `placeholder` - a `__PLACEHOLDER__` left in the copy.

Review's job:

- A slot that is filled and wrong: a `Done means` whose check nobody can run, a `When blocked` that means "push through", a pointer that exists and names the wrong section.
- A task file that carries a lesson from an earlier failed run as a prohibition. A lesson about the subagent belongs in the worker file, and the procedure that dispatches work to a subagent is the place that rule is written.
- The boundary too tight to do the work, and the size of the task: both are judgements about one subagent, and the gate sees only the shape.

## Related
- [worker-file-format](../worker-file-format/) - the file for the same subagent across many tasks; a lesson about the subagent goes there, never into a task file.
- [charter-format](../charter-format/) - the charter a `Where the truth is` pointer names when the change has to obey a project's rules.
- [blueprint-format](../blueprint-format/) - the spec folder a pointer names when the change is designed work.

## Coverage
`check_task_file` checks every `*.task.md` under the path it is given: pointed at a file, that file; pointed at a directory, every task file below it. It skips any path containing `assets/fixtures` or `project/playground`, the trees the constitution exempts, and checks a fixture tree when pointed at one directly. It reads the `Repository:` line, the level-two headings outside fenced code blocks, and the code spans in the third slot. It checks the seven headings, their order, that each has text, that the placeholders are gone, and that each code span in the third slot that reads as a path - it holds a slash, or ends in a known file extension, with no whitespace, after any `:line` and `#fragment` is stripped - resolves under the repository. It opens no file it points at, reads no prose, and never runs the check a task file names.

## DONE means
- `python3 .agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py <the folder holding the task file>` exits 0, and
- `python3 .agents/skills/dev-pattern/task-file-format/scripts/check_task_file.py .` exits 0, and
- the diff shows none of the review-only Smells above.
