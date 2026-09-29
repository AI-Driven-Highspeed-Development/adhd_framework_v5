---
name: blueprint-format
description: >
  What does a correct blueprint folder look like, file by file? Use when
  creating, editing or reviewing anything under blueprints/ - a new folder,
  a 00-VISION, 01-ARCHITECTURE or 90-STATUS file, a numbered topic spec, a
  Status or Assumes line, a heading marker, a decision section, or a mermaid
  diagram.
metadata:
  category: dev-pattern
  version: "1"
  requires: ""
  gates: check_blueprint_format
  applies-to: "blueprints/**"
---

# Blueprint format

## When
Any work on a file under `blueprints/`: opening a blueprint folder, adding a topic spec, flipping a status line, adding a diagram, or reviewing a diff that does any of these. A blueprint is a design document with a lifecycle - it records what is being built and why, and it is never the home of a rule. The procedure for writing one is `author-blueprint`, which requires this pattern. The whole contract, with the reasons behind each rule, is [references/blueprint-format.md](references/blueprint-format.md).

## The way
One folder per piece of design work, and every file is numbered because the number is its slot:

```
blueprints/search-index/
├── 00-VISION.md          # why: problem, terms, goal - not edited once written
├── 01-ARCHITECTURE.md    # shape: parts and links to detail - same
├── 10-ranking.md         # topic specs, 10 to 79, lowercase-hyphen
├── 11-storage.md
└── 90-STATUS.md          # progress - the only file that changes freely
```

Every file opens with its title, a bare status word and an `Assumes:` line, as in this one made from the scaffold:

```markdown
# Search index — vision

Status: active

Assumes: nothing beyond the root charter.
```

- **Status** is one word from `draft | active | built | superseded | abandoned`, with nothing after it, because the registry copies it verbatim.
- **Headings** at `##` and `###` open with one marker from the contract's closed table (🎯 🧩 ⚖️ 🔨 📊 ⚠️ 🚫), and no marker appears anywhere else.
- **A decided question** sits in a ⚖️ decision section of the file that raised it until its rule reaches the charter, skill, pattern or code comment that enforces it; then the section is deleted.
- **Artifacts are shown, not named**: a tree for where things live, three real lines for a format, mermaid for relationships with node ids that are real artifact ids.
- **Scaffolds** for the three required files and a topic spec are in [assets/templates/](assets/templates/).
- **A folder without `90-STATUS.md`** predates the format and is held only to the status-line rule.

## Smells
Caught by `check_blueprint_format`, each as a FAIL or WARN line naming the file:

- `status ... is not one bare word` - progress or reasoning on the status line. Move progress into `90-STATUS.md` and reasoning into the prose.
- `slot` - a filename outside the legal slots. Renumber it as a topic spec, or move its content into the file that owns that content class; inventing a number is never the fix.
- `core-file ... is missing` - a folder with `90-STATUS.md` but without one of the other two required files.
- `assumes` - no `Assumes:` line. `Assumes: nothing beyond the root charter` is a legitimate value.
- `marker` - a glyph off the table, or one outside a heading's first character.
- `diagram` - a mermaid node id containing `/` that names nothing on disk.
- `placeholder` - a template placeholder such as `__BLUEPRINT_NAME__` left outside code in a file copied from the scaffolds.
- `WARN long-prose` - a paragraph over 450 characters, or more than three paragraphs in a row with nothing between them. Break the points out as bullets, or move detail into a topic spec.
- `WARN showing` - a file of three or more sections that shows no tree, excerpt or diagram (`00-VISION.md` and `90-STATUS.md` exempt).
- `WARN tree-width` - a drawn tree past 80 columns. Move the overflow out of the comment column into a bullet; never reflow a quoted file.

Review's job:

- A rule stated as though the blueprint were its home, or a decision section whose rule has already landed and was not deleted.
- An inventory - lists of modules, skills, gates or other blueprints' statuses - which the registry generates.
- A vision file drawing trees or formats, or an architecture file that only names its parts.
- A terms table offered as the introduction, or a term used before it is defined or linked.
- A headline sentence - a count, an "always" - that the detail under it contradicts.

## Related
- [skill-format](../skill-format/) and [charter-format](../charter-format/) - the matching contracts for the files that do carry rules, which a blueprint's decisions move into.

## Coverage
`check_blueprint_format` walks every `*.md` file under `blueprints/` for the status-line rule. For a folder holding a `90-STATUS.md` it also walks that folder's `*.md` files for legal filename slots, the three required files, the `Assumes:` line, template placeholders left outside code, section markers and mermaid node ids, and warns on paragraph length, paragraph runs, files that show nothing, and drawn trees past 80 columns. Markers inside fenced code blocks are quotations and are left alone; plain alphanumeric mermaid ids are aliases no script can tell from typos, so only ids containing `/` are resolved. Nothing checks the shape of a decision section. Link targets are `check_cif_references`'s job, registry freshness is `generate-registry`'s, and whether the prose can be understood is no script's.

## DONE means
- `python3 .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py .` exits 0 with its scanned-file and folder counts in the summary line, and
- every warning it printed was either fixed or consciously accepted rather than scrolled past, and
- the diff shows none of the review-only Smells.
