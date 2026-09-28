# Blueprint format contract (deep reference)

The canonical shape of everything under `blueprints/`. A blueprint is a design document with a lifecycle: it records what is being built and why, it is read by both humans and agents, and it is never authority - normative rules live in charters, skills and patterns (root charter, Part I: the five kinds of framework artifact).

## The problem this format solves

Blueprints have two readers with opposite appetites. A human needs the reason before the concept, the concept before the detail, and visual landmarks to navigate by. An agent needs the facts that decide things, at high density with no narrative to wade through. Writing separate documents for humans and agents breaks the single-source principle, while generating multiple views adds synchronization overhead and document drift.

The resolution is to split files by **how often their content changes** rather than by audience, so that each reader gets a natural entry point while every fact still exists exactly once.

| Class | File | How it changes | Who enters here |
|---|---|---|---|
| Rationale - the problem, the terms, the goal | `00-VISION.md` | not edited once written | humans, and agents asking "why does this exist" |
| Shape - components, boundaries, flows, diagrams | `01-ARCHITECTURE.md` | not edited once written | whoever needs to know how the pieces fit |
| Detail - one topic per file | `10-<topic>.md` to `79-<topic>.md` | revised while its question is open, not edited once it closes | whoever implements that topic |
| Progress - step states, the next action | `90-STATUS.md` | the only file that changes freely | agents asking "where are we" |

Three of the four classes stop changing once written, so confirming a blueprint has not drifted means reading one short file rather than re-reading the whole folder. That is the whole point: the format is optimised for the cost of *verifying* a blueprint, because that is the cost that gets paid over and over.

### Decided questions are blueprint content, and only temporarily

A question decided during the work is written into the blueprint file that raised it, in a **decision section** - a heading carrying the ⚖️ marker, holding the answer, the reason, and what it rules out. Blueprint prose refers to it by that name rather than by the glyph, because a marker loose in a sentence breaks the grep the marker exists for. That is the whole record, and it is deliberately temporary. The decision is finished when its rule reaches the place that enforces it - a charter section, a skill step, a pattern, a module charter, or a comment beside the code it constrains - and the blueprint's copy is then deleted, since the reason now sits where a reader meets it exactly when it applies.

So a decision section is a to-do, not an archive. A blueprint being retired with decision sections still in it is a blueprint with unfinished work: either the rule moves out, or the answer was never worth keeping. Nothing cites a decision section from outside the blueprint folder, because everything in one is either about to move or about to die.

Two things follow, and they are the traps this replaces. There is no permanent store of past decisions anywhere in the framework, and building one is the mistake that keeps suggesting itself: such a store is unreachable from where questions actually get asked, because a reader puzzled by strange code reads the code, its comment and `git log` - never a directory of past answers. And the reason a rejected alternative is worth remembering is that it is a prohibition, which is a rule, which belongs in a charter with its reason attached. Everything not in one of those two buckets is history, and history is the commit log's job.

## Folder shape

One piece of design work per folder, `blueprints/<name>/`. Every file is numbered, and the number is not decoration - it is the slot.

- `00-VISION.md`, `01-ARCHITECTURE.md`, `90-STATUS.md` are the three required files, at exactly those numbers, with exactly those names.
- `10-` to `79-` hold topic specs, named lowercase-hyphen: `12-import-graph.md`, `31-wiring.md`. Grouping inside the range is the author's own - tens for one theme, twenties for another - and no doctrine governs it.
- Every other filename is illegal. Not reserved for later, illegal: a number outside the table is rejected by the gate, which is what stops an empty slot from being colonised by a second copy of something that already has a home.

Uppercase names are framework slots and lowercase names are the author's own files. That is the whole convention, and it means a reader can tell at a glance which files the format demands and which ones this blueprint's author added.

### Topic specs are the detail tier

A spec is not an occasional extra for unusually large blueprints. It is where detail belongs, and using it is what keeps the two core files that are not edited once written short enough to stay readable. When `01-ARCHITECTURE.md` starts to swell, the swollen part becomes a spec and the architecture file keeps the shape and links to it. A blueprint with no specs at all is a small blueprint, not a virtuous one.

If a blueprint ever wants more than the seventy available spec slots, it is not one piece of work. It should be split into several blueprints, which is a better failure mode than a folder holding seventy files.

## The Status line

Every blueprint file's first line after its title is a status line and nothing else: `Status: draft`, one value from `draft | active | built | superseded | abandoned`, no trailing prose. The registry projects these lines verbatim, so narrative on a status line becomes narrative in REGISTRY.md, and a fact restated there (a date, a commit hash, a step count) rots with no gate able to see it. Progress belongs in `90-STATUS.md`; the reason belongs in the prose under the heading.

## The Assumes line

Directly under the status line, every blueprint file carries `Assumes:` followed by links to what its reader must already know - charter sections, skills, patterns, other blueprints. Nothing else in this format does as much work: an author forced to enumerate the reader's prerequisites cannot silently assume the reader shares the author's context, which is the single most common way a blueprint becomes unreadable to everyone except the person who wrote it. `Assumes: nothing beyond the root charter` is a legitimate value, and a common one.

## Section markers

Headings in blueprint files carry a marker from this closed set, as the first character of the heading text:

| Marker | Section kind |
|---|---|
| 🎯 | the goal, the problem, why this blueprint exists |
| 🧩 | concepts, how the pieces fit |
| ⚖️ | a **decision section**: a decided question, or a set of them, waiting to reach the rule that enforces it |
| 🔨 | work, steps, procedure |
| 📊 | status, progress |
| ⚠️ | a risk, a limitation, an open question |
| 🚫 | a non-goal, something deliberately not built |

Rules: markers appear only in `##` and `###` headings, one per heading, never inline in prose, and never outside this table. The set is closed because a marker's value comes entirely from meaning the same thing every time - then it is a type tag rather than decoration, and it serves both readers at once: a human scans for the coloured shape, and an agent greps `^## ⚖️` to collect every decision section in the repo. A marker used loosely is worse than no marker, because it teaches the reader that the shapes carry no information. The set is defined here alone, so replacing the glyphs with ASCII tags later is a one-file change.

## Layering: how a blueprint file is built

A blueprint made of paragraph after paragraph is unreadable to a human and no denser for an agent - it is worse for both at once. So structure is not a style preference here.

- **Heading levels carry meaning.** H1 names the blueprint and the file kind. H2 is a marked section. H3 is a sub-topic. There is no H4: a blueprint needing four levels is a blueprint whose specs have not been split out.
- **Every H2 opens with one lead line** saying what the section is for, then goes into structure. A section that opens straight into bullets makes the reader infer the frame from the contents.
- **Facts go in the smallest structure that holds them.** A table for enumerable facts, bullets for a set of claims, a tree for anything spatial, a fenced excerpt for anything whose exact text matters, mermaid for relationships, flowing prose only for an argument that genuinely has to flow.
- **Bullets carry a bold lead-in** naming the point, then the detail on the same line. A reader scanning only the bold text should still come away with the section's claims.
- **Nesting stops at two levels.** Deeper hierarchy belongs in a table.

Three shapes the gate warns about. Two are prose too long to read comfortably, measured in a repo that forbids hand-made line breaks: a single paragraph over roughly 450 characters, and more than three consecutive paragraphs in one section with no bullet, table, diagram or sub-heading between them. The third is a file of several sections that never shows anything at all - no tree, no excerpt, no diagram. `00-VISION.md` is exempt from that third warning, because this contract forbids drawings there; the architecture file and the topic specs are where a missing picture is a real defect. `90-STATUS.md` is exempt too, because a tree in a progress file is decoration. All three are warnings rather than failures, because some arguments really do need four paragraphs and a short file may legitimately have nothing to show, but a file collecting them is a file nobody will read twice.

## Showing the artifact

A blueprint describes things that will exist: files, directories, formats, ids, tags. Naming them is not describing them. The reader who matters is a human deciding whether the design is right, and they cannot judge a design whose pieces they cannot picture - so a blueprint that only names its artifacts has failed at its one job while looking complete.

- **Every artifact the blueprint says will exist is shown once**, at the first place it carries weight, at the smallest size that transmits the shape. Once, not at every mention, and not in a gallery at the end.
- **Where something lives is a picture, not a sentence.** A directory tree with inline comments answers "where does this go" in one glance and survives translation; prose describing a hierarchy makes the reader build the tree themselves and get it wrong.
- **Where something is a format, show the text.** An id scheme, a status line, a tag, a frontmatter field: quote three real lines of a real file. A reader who has seen the line recognises it later; a reader who has only read about it does not.
- **Prefer a real excerpt to an invented one.** A real one can be checked against its source and will be noticed when it goes stale. An invented illustration is just more prose that can rot quietly.
- **Keep a drawn block inside 80 columns.** A tree diagram depends on visual alignment; viewports narrower than the longest line cause awkward line wrapping that destroys readability. Whatever does not fit leaves the comment column and becomes a bullet under the block. The exception is a faithful excerpt of a real file, which may be any width: never reflow a quotation to make it fit, because a quotation that has been tidied has stopped being evidence.
- **Illustrations are legal here, and rules are not.** This is the one place the distinction bites: a blueprint may render what a charter's tree or a gate's output looks like, because an illustration carries no authority (root charter, Operating discipline: "Show the shape, state the rule once"). What it may not do is state the rule itself, which stays where it is enforced.

### Diagrams

Mermaid diagrams are encouraged - they compress relationships better than prose and both readers parse them. One constraint keeps them honest: every node ID must be a real artifact ID (a module directory, a port name, a skill or pattern name) or an alias declared in the surrounding text. Diagram rot is almost always labels drifting from the things they describe, and labels that are IDs can be checked mechanically while prose labels cannot.

## Language

Write for a reader who was not in the room. Concretely:

- Any term that is not ordinary English is defined at first use or linked to where it is defined. Jargon is not banned - a precise term is often shorter - but an undefined term stops the reader, and the author is always the last person able to notice it.
- No unexplained references to sessions, conversations, or prior work: "as discussed" and "the approach we agreed" are invisible to every future reader.
- **The subject comes before the argument.** Reason before concept and concept before detail, but a reason is a reason *about* something, and a reader who has not been shown the thing cannot judge an argument over it. So `00-VISION.md` says in its first lines what the work produces and what changes because of it, in concrete plain terms, and argues afterwards. Leading with mechanism is still wrong; leading with nothing at all is worse.
- **The two entry files split abstract from concrete, and neither may drift into the other.** `00-VISION.md` carries what was encountered, what will be done about it, and the reasoning - no directory trees, no file formats, no drawn shapes. `01-ARCHITECTURE.md` carries the shape: the annotated tree, what each part is for, and where a reader would find it. A vision file that starts drawing layouts has become a second architecture file, and an architecture file that only names its parts has left the reader with vocabulary.
- **A terms table is not an introduction.** It hands the reader vocabulary for something they have not seen, which is the cheapest way to make a vision file complete and useless at the same time. Define each term where it first carries weight, and keep any table for re-lookup rather than for first contact.
- Flowing single-line paragraphs, no hand-wrapped lines (root charter, Operating discipline: "No hand-made line breaks").

## What a blueprint must not contain

- **Normative text.** A blueprint may *propose* a rule, but the rule becomes real only by moving into a charter, a skill or a pattern. Implementation is what performs that move.
- **A rule stated as though this were its home.** A blueprint may decide a question and hold the answer while it is unfinished, but the moment that answer is a rule someone must obey, it belongs in the charter, skill or pattern that enforces it - and the blueprint's copy goes away. A blueprint is never a citation target: "the blueprint says" stops being true the day the blueprint is edited, and no gate can see it happen.
- **Inventories**: lists of modules, skills, gates or other blueprints' statuses. Those live in the generated registry, and a hand-written copy is the one that rots first.
- **Law text presented as law.** Cite laws by number, with an exact quote of the charter's words if a reminder helps. Showing what a chartered artifact looks like is not restating - see "Showing the artifact" above - and the test is whether a reader could mistake the passage for the rule's home.
- **Another blueprint's progress.** Link to that blueprint's `90-STATUS.md`.
- **An index of itself.** Numbered files are self-ordering; a table of contents inside a blueprint folder is an inventory of the folder it sits in.

## Legacy blueprint folders

Blueprint folders that predate this contract keep their existing shape: they are a dated design record, and restructuring them would churn history for no gain. Only the status-line rule applies retroactively, because the registry projects those lines and a narrative status line pollutes REGISTRY.md.

A blueprint folder declares itself as using the full format by having a `90-STATUS.md`, and the gate keys off exactly that. The signal has to be a name no pre-contract folder could already own, which rules out `00-VISION.md` and `01-ARCHITECTURE.md` - both are names a legacy folder may already use, and keying on either would drag exempt history into full enforcement.
