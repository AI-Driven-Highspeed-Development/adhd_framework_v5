---
name: blueprint-format
description: >
  What does a correct blueprint folder look like, file by file? Use when
  creating, editing or reviewing anything under blueprints/ - a new folder,
  a 00-VISION, 01-ARCHITECTURE or 90-STATUS file, a numbered topic spec, a
  Status or Assumes line, a heading marker, a decision section, a mermaid
  diagram, or how the prose of any of them reads.
metadata:
  category: dev-pattern
  version: "4"
  requires: ""
  gates: check_blueprint_format
  applies-to: "blueprints/**"
---

# Blueprint format

## When
Any work on a file under `blueprints/`: opening a blueprint folder, adding a topic spec, flipping a status line, adding a diagram, or reviewing a diff that does any of these. A blueprint is a design document with a lifecycle - it records what is being built and why, and it is never the home of a rule. The procedure for writing one is `author-blueprint`, which requires this pattern. The whole contract, with the reasons behind each rule, is [references/blueprint-format.md](references/blueprint-format.md).

## The way
One folder per piece of design work, and every file is numbered because the number is its slot. Each file holds one level of abstraction, so a reader who loses the thread knows which file to reopen:

```
blueprints/search-index/
├── 00-VISION.md          # why it must exist - not edited once written
├── 01-ARCHITECTURE.md    # how the pieces fit - same
├── 10-ranking.md         # how one piece works, 10 to 79, lowercase-hyphen
├── 11-storage.md
├── stubs/                # optional: thin typed interface stubs (any language)
└── 90-STATUS.md          # where it stands - the only file that changes freely
```

Every file opens with its title, a bare status word and an `Assumes:` line, then a lead paragraph, as in this one made from the scaffold:

```markdown
# Search index — vision

Status: active

Assumes: nothing beyond the root charter.

This work builds **a search index the docs site queries directly**, so ...
```

- **Status** is one word from `draft | active | built | superseded | abandoned`, with nothing after it, because the registry copies it verbatim.
- **Headings** at `##` and `###` open with one marker from the contract's closed table (🎯 🧩 ⚖️ 🔨 📊 ⚠️ 🚫), and no marker appears anywhere else. An `###` heading states its point as a short sentence, so the headings alone give the argument.
- **Prose is short narrative**; bullets and tables hold only enumerable sets. One phrase per paragraph is bold - its point - so the bold alone tells the story, and a term is italic once, where it is introduced and defined.
- **The vision holds only what would survive a different design**: the situation today, its one root cause with verified symptoms as examples, the end state as answers mirroring the problem, and the limits and non-goals of the idea. Diagrams of the situation belong there; trees and formats do not.
- **A decided question** sits in a ⚖️ decision section of the file that raised it until its rule reaches the charter, skill, pattern or code comment that enforces it; then the section is deleted.
- **A feature nobody asked for** is designed in its topic spec marked as waiting for a yes, and listed in the Open table of `90-STATUS.md` with what declining it removes.
- **Artifacts are shown, not named**: a tree for where things live, three real lines for a format, mermaid for relationships with node ids that are real artifact ids, each diagram right after the paragraph naming its parts.
- **Scaffolds** for the three required files and a topic spec are in [assets/templates/](assets/templates/).
- **Optional `stubs/` subfolder** holds thin typed interface stubs in any language during design (`draft` or `active`), so topic specs point to real signatures instead of duplicating method tables; stubs move into `modules/` when implementation starts and are removed before marking the blueprint `built` or `superseded`.
- **Every folder is held to the whole format.** The three required files, the topic-spec slots, the Assumes line and the section markers all apply. A folder missing one of them fails.

## Smells
Caught by `check_blueprint_format`, each as a FAIL or WARN line naming the file:

- `status ... is not one bare word` - progress or reasoning on the status line. Move progress into `90-STATUS.md` and reasoning into the prose.
- `slot` - a filename outside the legal slots. Renumber it as a topic spec, or move its content into the file that owns that content class; inventing a number is never the fix.
- `core-file ... is missing` - a blueprint folder missing one of the three required files.
- `assumes` - no `Assumes:` line. `Assumes: nothing beyond the root charter` is a legitimate value.
- `marker` - a glyph off the table, or one outside a heading's first character.
- `diagram` - a mermaid node id containing `/` that names nothing on disk.
- `placeholder` - a template placeholder such as `__BLUEPRINT_NAME__` left outside code in a file copied from the scaffolds.
- `WARN long-prose` - a paragraph over 450 characters, or more than three paragraphs in a row with nothing between them. Split the paragraph at a sentence, put an enumerable set into bullets, or move detail into a topic spec.
- `WARN showing` - a file of three or more sections that shows no tree, excerpt or diagram (`00-VISION.md` and `90-STATUS.md` exempt).
- `WARN tree-width` - a drawn tree past 80 columns. Move the overflow out of the comment column into a bullet; never reflow a quoted file.
- `WARN stubs` - a `built`, `superseded` or `abandoned` blueprint still holds files in `stubs/`. Move them into `modules/` or remove `stubs/` before retiring.

Review's job:

- A rule stated as though the blueprint were its home, or a decision section whose rule has already landed and was not deleted.
- An inventory - lists of modules, skills, gates or other blueprints' statuses - which the registry generates.
- A vision sentence a different design would make false, a vision drawing trees or formats, or an architecture file that only names its parts.
- A problem section that lists symptoms without naming their cause, names a tool or service without saying what it is, or states a fact nobody checked.
- A consumer section that changes a product without matching how that product works today: the request it sends, the reply it reads, how its stop reaches the work, and every step an outside system does for it on the way.
- An end state that does not answer the problems in the order they were raised.
- A feature that answers no observed problem, written as agreed instead of waiting in `90-STATUS.md`.
- A heading that teases instead of stating its point, a section of bullets that should have been a story, or bold so dense or so sparse that reading it alone does not give the story.
- A terms table offered as the introduction, a term used before it is defined or linked, or an author-invented name where the owner's word exists.
- A diagram far from the text naming its parts, a before-and-after pair drawn in different layouts, or a diagram nobody rendered.
- A headline sentence - a count, an "always" - that the detail under it contradicts.

## Related
- [skill-format](../skill-format/) and [charter-format](../charter-format/) - the matching contracts for the files that do carry rules, which a blueprint's decisions move into.

## Coverage
`check_blueprint_format` walks every `*.md` file under `blueprints/` for the status-line rule, and every blueprint folder for legal filename slots, the three required files, the `Assumes:` line, template placeholders left outside code, section markers and mermaid node ids, and warns on paragraph length, paragraph runs, files that show nothing, and drawn trees past 80 columns. Markers inside fenced code blocks are quotations and are left alone; plain alphanumeric mermaid ids are aliases no script can tell from typos, so only ids containing `/` are resolved. Nothing checks the shape of a decision section, mermaid syntax, or how the prose reads - headings, bold, the vision's content and the status file's Open table are review items. Link targets are `check_cif_references`'s job, registry freshness is `generate-registry`'s.

## DONE means
- `python3 .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py .` exits 0 with its scanned-file and folder counts in the summary line, and
- every warning it printed was either fixed or consciously accepted rather than scrolled past, and
- every mermaid diagram in the changed files was rendered without error, and
- the diff shows none of the review-only Smells.
