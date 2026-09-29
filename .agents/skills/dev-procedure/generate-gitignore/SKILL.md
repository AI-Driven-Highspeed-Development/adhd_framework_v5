---
name: generate-gitignore
description: >
  Use when the root .gitignore has no framework block yet, when the block's
  seed has changed, when a commit is refused because the block is stale, or
  when adding an ignore rule anywhere. Writes the framework block of the
  root .gitignore from its seed, keeps the project's own entries, and
  checks the result with the ignore gate.
metadata:
  category: dev-procedure
  version: "1"
  requires: gitignore-format
  gates: "generate_gitignore, check_gitignore"
---

# Generate gitignore

## When
The root `.gitignore` is missing its framework block (a new project, or one adopting the framework), the seed in gitignore-format's `assets/` changed, or the commit hook reported the block stale. Also whenever a rule needs adding: this procedure says where it goes, and gitignore-format, which it requires, says what a correct result looks like.

## Steps
1. **Run the generator:** `python3 .agents/skills/dev-procedure/generate-gitignore/scripts/generate_gitignore.py . --write`. It rewrites only the lines between the markers, and places the block at the top when there is none.
2. **Read what it printed.** A "dropped" line repeated a block entry outside the markers and was removed; nothing else outside the markers changes.
3. **A rule you are adding goes where gitignore-format puts it:** in a `.gitignore` inside the folder it applies to when that folder is a module, a playground folder or a `project/share/<kind>/` folder, and below the block in the root file otherwise. Never inside the markers - the next run erases it.
4. **Run the ignore gate:** `python3 .agents/skills/dev-pattern/gitignore-format/scripts/check_gitignore.py .`. A `tracked-ignored` line names a file committed before its rule existed; it stays published until it is removed from the index with `git rm --cached <path>`, which keeps the file on disk. Tell the user which files those are before running it, since removing them from the index deletes them from the repository on the next commit.
5. **Commit the `.gitignore` changes** together with whatever made them necessary.

## Edge cases
- **The generator reports a marker problem** - one marker without its pair, or two blocks. It writes nothing, because it cannot tell which lines the project meant to keep. Fix the markers by hand, then run step 1 again.
- **A project line un-ignores a block entry** with `!` (for example `!.env`): the gate fails it as `required`. Delete the line; a secret never needs to be tracked.
- **A file that must stay private is already in git history:** removing it from the index stops future commits, not past ones. Say so to the user; rewriting history is theirs to decide.

## DONE means
- `python3 .agents/skills/dev-procedure/generate-gitignore/scripts/generate_gitignore.py . --check` exits 0, and
- `python3 .agents/skills/dev-pattern/gitignore-format/scripts/check_gitignore.py .` exits 0.
