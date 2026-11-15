---
name: gitignore-format
description: >
  Which files does git ignore, and where is each ignore rule written, so
  that no secret, runtime data or large download is ever committed? Use when
  adding, editing or reviewing any .gitignore - the root file with its
  framework block, or one inside a module, a module's playground folder or a
  project/share/ folder - or when a tracked file turns out to be one that
  should have been ignored.
metadata:
  category: dev-pattern
  version: "2"
  requires: ""
  gates: check_gitignore
  applies-to: "**/.gitignore"
---

# Gitignore format

## When
Any change to what git ignores: a module that starts writing build output or caches into its own folder, an experiment in a playground folder that produces files, a large download under `project/share/`, a new secret file, or a review of a diff that touches any `.gitignore`. Where state, config, shared resources and playground folders live is set by the [root charter](../../../../AGENTS.md), Part I, section Storage and config; this pattern fixes which of them git ignores and where each rule is written.

## The way
Ignore rules live in three places. The root `.gitignore` opens with a framework block written by the generator in [generate-gitignore](../../dev-procedure/generate-gitignore/) from the seed [assets/framework-block.gitignore](assets/framework-block.gitignore), followed by the project's own entries:

```gitignore
# >>> adhd:gitignore v1 | framework managed - do not edit inside the markers; generate-gitignore rewrites this block
.env
project/state/
__pycache__/
# <<< adhd:gitignore

.venv/
*.log
```

Rules for one folder go in a `.gitignore` inside that folder, never in the root file:

```
<repo>/
├── .gitignore                        # framework block, then project entries
├── modules/<module_path>/.gitignore  # the module's own build output and caches
└── project/
    ├── config/                       # never ignored
    ├── state/                        # ignored whole, by the framework block
    ├── share/<kind>/.gitignore       # large downloads of that kind
    └── playground/<module_path>/.gitignore  # output the module's experiments produce
```

The required parts:

- **The framework block holds only what every project needs ignored:** `.env` for secrets, `project/state/` for runtime data, `__pycache__/` because the gate scripts are Python. Nothing inside the markers is edited by hand; the generator rewrites it, and the commit hook runs the generator with `--check`.
- **Project entries follow the block** - tool output that belongs to no one folder, such as a virtualenv or log files.
- **A nested `.gitignore` sits in a module's own folder, in its playground folder, or in one `project/share/<kind>/` folder.** Git applies a nested file only inside its folder, so a module's rules cannot reach past its subtree, and deleting the module deletes them.
- **`project/state/` needs no rule per module**, because the block ignores it whole.
- **Nothing under `project/config/` is ignored:** committed, reviewable settings are what that folder is for.
- **A folder whose whole content is a download** keeps only its `.gitignore` tracked:

```gitignore
# Model weights are large downloads, fetched on each machine.
*
!.gitignore
```

## Smells
Caught by `check_gitignore`, each as a FAIL line:

- `required` - `.env` or `project/state/` is not ignored, usually because a later line un-ignores it with `!`.
- `tracked-ignored` - a tracked file matches an ignore rule. The rule came after the commit; the file stays published until it is removed from the index.
- `config-ignored` - a rule matches something under `project/config/`.
- `root-rule` - the root `.gitignore` names a path under `modules/`, `project/playground/` or `project/share/`.
- `placement` - a nested `.gitignore` anywhere else, such as inside `internal/` or `blueprints/`.
- `escape` - a nested `.gitignore` line using `..`, which git never matches.

Caught by generate-gitignore's `--check`: a framework block that is missing, edited by hand, or out of date with its seed, and a project line repeating a block entry.

Review's job:

- A broad pattern such as `*.json` in the root file that also hides files someone will need to commit later.
- A secret kept in a file whose name no rule covers - it belongs in `.env`.

## Related
- [module-shape](../module-shape/) - the module folder and the playground folder a nested `.gitignore` sits in.
- [composition-root-shape](../composition-root-shape/) - the entry that reads the secrets `.env` holds.

## Coverage
`check_gitignore` asks git instead of parsing rules itself. It walks the root `.gitignore`, every nested `.gitignore` that is tracked or not ignored, the list of tracked files, and the files under `project/config/`. It checks that `.env` and `project/state/` are ignored, that no tracked file and nothing under `project/config/` matches a rule, the root file's lines for paths that belong in a nested file, and each nested file's folder and lines. It must be pointed at the top of a git work tree. It skips paths containing `assets/fixtures` when walking the real repo, and does not compare the framework block with its seed, which generate-gitignore's `--check` does.

## DONE means
- `python3 .agents/skills/dev-pattern/gitignore-format/scripts/check_gitignore.py .` exits 0, and
- `python3 .agents/skills/dev-procedure/generate-gitignore/scripts/generate_gitignore.py . --check` exits 0, and
- the diff shows none of the review-only Smells above.
