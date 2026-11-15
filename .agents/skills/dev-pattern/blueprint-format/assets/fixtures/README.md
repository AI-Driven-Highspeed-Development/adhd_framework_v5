# Fixture blueprints for the blueprint-format gate

A fake repo whose `blueprints/` tree breaks one rule per place. Point the gate at it as if it were a repo root:

```
python3 .agents/skills/dev-pattern/blueprint-format/scripts/check_blueprint_format.py \
  .agents/skills/dev-pattern/blueprint-format/assets/fixtures/broken
```

Every folder is checked in full. Folder `e1` has a `90-STATUS.md` and is missing the other two required files. Folder `e2` provides the files and breaks the rules inside them. Folder `e3` is one notes file with a legal status line and none of the three required files. Every planted fault must appear as its own FAIL line, and the four warned shapes as WARN lines - a clean run here means the gate has gone vacuous.

| File | Fault | Check |
|---|---|---|
| `e1/90-STATUS.md` | status line carries narrative | status |
| `e1/` | no `00-VISION.md`, no `01-ARCHITECTURE.md` | core-file |
| `e2/00-VISION.md` | marker outside the closed set; a mermaid id naming a missing path | marker, diagram |
| `e2/01-ARCHITECTURE.md` | one 450-plus-character paragraph; four consecutive paragraphs; a drawn tree past 80 columns | long-prose, tree-width (warnings) |
| `e2/05-early-spec.md` | numbered below the 10 to 79 spec range | slot |
| `e2/10-nothing-shown.md` | three sections, no tree, excerpt or diagram | showing (warning) |
| `e2/90-STATUS.md` | no status line, no assumes line | status, assumes |
| `e3/notes.md` | illegal filename, and the folder has none of the three required files | slot, core-file |

A blueprint's decision sections have no shape rules of their own, so nothing here fixtures them.
