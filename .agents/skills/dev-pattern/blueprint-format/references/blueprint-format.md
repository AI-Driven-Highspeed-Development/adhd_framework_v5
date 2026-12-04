# Blueprint format contract (deep reference)

The canonical shape of everything under `blueprints/`. A blueprint is a design document with a lifecycle: it records what is being built and why, it is read by both humans and agents, and it is never authority - normative rules live in charters, skills and patterns (root charter, Part I: the five kinds of framework artifact).

## The problem this format solves

Blueprints have two readers with opposite appetites. A human needs the reason before the concept, the concept before the detail, and visual landmarks to navigate by. An agent needs the facts that decide things, at high density with no narrative to wade through. Writing separate documents for humans and agents breaks the single-source principle, while generating multiple views adds synchronization overhead and document drift.

The resolution has two halves. Files are split by **how often their content changes**, so that confirming a blueprint has not drifted means reading one short file. And each file holds **one level of abstraction**, so that a reader who forgets something knows which file to go back to without searching:

| Class | File | Level | How it changes | Who enters here |
|---|---|---|---|---|
| Existence - the situation, the root cause, the end state | `00-VISION.md` | why this must exist | not edited once written | humans, and agents asking "why does this exist" |
| Shape - pieces, boundaries, how a request travels | `01-ARCHITECTURE.md` | how the pieces fit | not edited once written | whoever needs to know how the pieces fit |
| Detail - one topic per file | `10-<topic>.md` to `79-<topic>.md` | how one piece works | revised while its question is open, not edited once it closes | whoever implements that topic |
| Progress - step states, the next action, what waits for a decision | `90-STATUS.md` | where the work stands | the only file that changes freely | agents asking "where are we" |

Three of the four classes stop changing once written. The format is optimised for the cost of *verifying* a blueprint, because that is the cost that gets paid over and over.

### Decided questions are blueprint content, and only temporarily

A question decided during the work is written into the blueprint file that raised it, in a **decision section** - a heading carrying the ⚖️ marker, holding the answer, the reason, and what it rules out. Blueprint prose refers to it by that name rather than by the glyph, because a marker loose in a sentence breaks the grep the marker exists for. That is the whole record, and it is deliberately temporary. The decision is finished when its rule reaches the place that enforces it - a charter section, a skill step, a pattern, a module charter, or a comment beside the code it constrains - and the blueprint's copy is then deleted, since the reason now sits where a reader meets it exactly when it applies.

So a decision section is a to-do, not an archive. A blueprint being retired with decision sections still in it is a blueprint with unfinished work: either the rule moves out, or the answer was never worth keeping. Nothing cites a decision section from outside the blueprint folder, because everything in one is either about to move or about to die.

Two things follow, and they are the traps this replaces. There is no permanent store of past decisions anywhere in the framework, and building one is the mistake that keeps suggesting itself: such a store is unreachable from where questions actually get asked, because a reader puzzled by strange code reads the code, its comment and `git log` - never a directory of past answers. And the reason a rejected alternative is worth remembering is that it is a prohibition, which is a rule, which belongs in a charter with its reason attached. Everything not in one of those two buckets is history, and history is the commit log's job.

### A feature nobody asked for waits in the status file

While designing, an author often sees features the work could have that answer no problem anyone has hit: a capability a library offers, a case that might come up. Writing them into the vision or the architecture as though they were agreed is how a design grows past its request without anyone deciding it should.

So a feature that answers no observed problem is **a decision waiting for the owner**. It may be designed in full, in the topic spec it belongs to, with each of its sections saying it waits for a yes. It is listed in `90-STATUS.md` under Open, in one table, so the owner answers all of them in one place:

| Feature | What it would answer | Designed in | If declined |
|---|---|---|---|
| Answers forced into a fixed shape | checks a program reads; only the demo uses one | `10-loop.md` | the config loses `response_schema` |

The last column is the test that the feature was designed separably: if declining it means more than deleting its code, it was woven into the core and has to be pulled back out before the owner can answer freely. Once the owner answers, an agreed feature loses its marking and a declined one is deleted from the spec.

## Folder shape

One piece of design work per folder, `blueprints/<name>/`. Every file is numbered, and the number is not decoration - it is the slot.

- `00-VISION.md`, `01-ARCHITECTURE.md`, `90-STATUS.md` are the three required files, at exactly those numbers, with exactly those names.
- `10-` to `79-` hold topic specs, named lowercase-hyphen: `12-import-graph.md`, `31-wiring.md`. Grouping inside the range is the author's own - tens for one theme, twenties for another - and no doctrine governs it.
- `stubs/` is an optional, language-neutral subfolder holding thin typed interface stubs (public names, parameter/return types and one-line docstrings, in any language) while the blueprint is `draft` or `active`, so topic specs can link directly to them instead of duplicating method tables. Stubs are not subject to Markdown slot or prose checks; they move into `modules/` when implementation begins and are removed before marking the blueprint `built`, `superseded` or `abandoned`.
- Every other filename or subdirectory is illegal. Not reserved for later, illegal: any loose non-Markdown file, unknown subdirectory, or number outside the table is rejected by the gate, which is what stops an empty slot from being colonised by a second copy of something that already has a home.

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

The usual arrangement puts the marker on each `##` section and leaves the `###` headings under it unmarked, since they inherit the section's kind.

## Layering: how a blueprint file is built

A wall of paragraphs is unreadable to a human, and a wall of bullets is no better: it hands the reader conclusions without the thread that connects them, so they cannot rebuild the argument when one point is forgotten. The shape that works for both readers is short narrative under headings that state their point, with a few marked phrases a scanning reader can follow.

### Headings carry the argument

- **Heading levels carry meaning.** H1 names the blueprint and the file kind. H2 is a marked section of a kind from the table. H3 is one point inside it. There is no H4: a blueprint needing four levels is a blueprint whose specs have not been split out.
- **An H3 states its point as a short sentence.** "Root cause: n8n owns every setting of the agent", not "Root cause" and not "One change at the root". A reader who reads only the headings should come away with the file's argument, in order. A heading that teases instead of telling - a promise, a riddle, a slogan - forces the reader into the paragraph to find out what it meant, which is exactly the work a heading exists to save.
- **Every file opens with a lead paragraph** under its Assumes line: one or two sentences saying what this file covers, with the claim that matters in bold. A reader who stops there knows whether to read on.

### Paragraphs tell a story

- **Narrative for anything with a cause, a sequence or a reason.** A paragraph of two to four sentences that says what happens and why carries the connections between facts; the same facts as bullets drop them. The gate's warnings below keep paragraphs short.
- **Bullets and tables only for enumerable sets** - several items of the same kind that a reader compares or looks up: requirements, failure modes, fields, test cases. A bullet carries a bold lead-in naming its point, then the detail on the same line. Nesting stops at two levels; deeper hierarchy belongs in a table.
- **A tree for anything spatial, a fenced excerpt for anything whose exact text matters, mermaid for relationships** - see "Showing the artifact" below.

### Marks let a scanning reader follow the story

- **Bold the point of each paragraph, and only the point.** One phrase per paragraph, sometimes two, chosen so that reading the bold phrases alone, top to bottom, tells the story of the file. In practice that lands around fifteen to twenty per cent of the words; much more and the bold stops standing out, much less and the scanning reader has nothing to follow.
- **Italic marks a term at the moment it is introduced**, in the sentence that defines it: "it runs in *n8n*, a visual workflow tool in a Docker container". After that the term is plain text. A reader who meets the term later and has forgotten it can scan back for the one italic occurrence.

### What the gate warns about

Three shapes the gate warns about. Two are prose too long to read comfortably, measured in a repo that forbids hand-made line breaks: a single paragraph over roughly 450 characters, and more than three consecutive paragraphs in one section with no bullet, table, diagram or sub-heading between them. The third is a file of several sections that never shows anything at all - no tree, no excerpt, no diagram. `00-VISION.md` is exempt from that third warning, because a vision may legitimately have nothing to draw; the architecture file and the topic specs are where a missing picture is a real defect. `90-STATUS.md` is exempt too, because a tree in a progress file is decoration. All three are warnings rather than failures, because some arguments really do need four paragraphs and a short file may legitimately have nothing to show, but a file collecting them is a file nobody will read twice.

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

- **A diagram comes right after the paragraph that names its parts.** The reader meets each part in words first and then sees how the parts connect; a diagram before its text is a puzzle, and one three sections later is a gallery.
- **Labels are plain words** - "Poster file server", "Model server" - unless the node is a real artifact, in which case it carries the artifact's id.
- **A before-and-after pair shares its layout and its node names**, so the difference between the two pictures is the change and nothing else. A reader comparing two diagrams that are drawn differently compares the drawings, not the designs.
- **The diagram types are flowchart and sequence diagram** for nearly everything: a flowchart for structure, causes and decisions, a sequence diagram for a request travelling between parts over time.
- **Every diagram is rendered once before the file is called done.** The gate checks node ids, not syntax, and a diagram that fails to parse shows the reader an error box where the picture was.

## Language

Write for a reader who was not in the room. Concretely:

- Any term that is not ordinary English is defined at first use, in italic, or linked to where it is defined. Jargon is not banned - a precise term is often shorter - but an undefined term stops the reader, and the author is always the last person able to notice it.
- **A term the owner introduced is the term**, used as the owner used it; a name the author invented needs the owner's approval before it goes into the file (root charter, Operating discipline: "Describe, don't coin"). Where the author's word and the owner's word name the same thing, the owner's word wins.
- No unexplained references to sessions, conversations, or prior work: "as discussed" and "the approach we agreed" are invisible to every future reader.
- **A terms table is not an introduction.** It hands the reader vocabulary for something they have not seen, which is the cheapest way to make a vision file complete and useless at the same time. Define each term where it first carries weight, and keep any table for re-lookup rather than for first contact.
- **Claims about today's system are checked.** Every statement of what exists, what broke or what a number is was read in the repository, its history or a measured run, and numbers are not rounded. A problem section the author did not verify is a story the reader cannot trust. The same holds for a section describing how a product will use the design: its request and reply formats, its stop path and the steps an outside system performs for it are read from the product's code, because those seams are where a design written from memory fails.
- Flowing single-line paragraphs, no hand-wrapped lines (root charter, Operating discipline: "No hand-made line breaks").

## What each file holds

### The vision says why this must exist, and nothing about how it works

`00-VISION.md` is the file a reader returns to when they have lost the thread, so it carries only what would stay true if the whole design changed and the goal did not. That is the test for every sentence in it: if a different design would make the sentence false, the sentence is design and belongs in the architecture file or a topic spec. How tools run, which objects exist, what a function returns - all of that is the design's nature, not the work's reason to exist.

It is written as a story in this order:

1. **A lead paragraph** under the Assumes line: what the work produces and what changes because of it, in concrete plain terms. The subject comes before the argument, because a reader who has not been shown the thing cannot judge an argument about it.
2. **The situation today**, as background. Every named thing - a tool, a service, a protocol - is introduced in a clause the first time it appears, because "n8n" and "Stop" mean nothing to a reader who has never seen them. A diagram of how things connect today belongs here when the situation has parts.
3. **The root cause**, stated once, as a heading. Symptoms follow as examples that show the cause at work, each one verified. A list of symptoms with no cause overwhelms the reader and invites fixing them one by one, which leaves the cause in place. A diagram from the cause to its symptoms helps when there are more than two.
4. **Alternatives the reader would think of**, and why they fail, when the work is building something that might already exist. A small comparison table works well here.
5. **What done looks like**, as answers that mirror the problem: each symptom or cause named above gets its answer, in the same order, so the reader can check one against the other. A diagram of the end state, drawn in the same layout as the diagram of today, shows the change at a glance. The section closes with one sentence stating when the work is done, as something a reader could check.
6. **Known limits** - what the idea itself will not fix even when it succeeds - and **non-goals** - what the idea deliberately leaves out - each with its reason in the same breath. A limit or non-goal that exists only because of a design choice belongs to the file that made the choice.

Diagrams in the vision draw the situation: today, the cause and its symptoms, the end state. Directory trees and file formats never appear here, because they are design; a vision that starts drawing layouts has become a second architecture file.

### The architecture shows the shape and walks one real request through it

`01-ARCHITECTURE.md` carries the pieces, their boundaries and how they connect: a diagram of the shape, the annotated directory tree, and one short entry per piece linking the topic spec where its detail lives. An architecture file that only names its parts has left the reader with vocabulary.

It then follows **one real request** through the pieces, as a sequence diagram with a few lines of narrative, so the reader sees the shape working rather than standing still. Decisions that shape the whole design - not one piece - sit here, each as a heading stating the decision. Weak points close the file: the parts known to be provisional, and what would force them to change.

### A topic spec is enough to implement one piece

A topic spec states what its piece must achieve, as headings that each state one requirement, then how it works, its decisions, and its risks. Someone who reads only the spec and its Assumes links can implement the piece. A list of the tests the piece needs fits under its risks or in its own section.

### The status file says where things stand in its first sentence

`90-STATUS.md` opens with one bold sentence giving the state of the whole work. Then the steps table, exactly one next action with what done means for it, the Open section holding questions that block progress and the table of features waiting for the owner, and the evidence for what was verified.

## What a blueprint must not contain

- **Normative text.** A blueprint may *propose* a rule, but the rule becomes real only by moving into a charter, a skill or a pattern. Implementation is what performs that move.
- **A rule stated as though this were its home.** A blueprint may decide a question and hold the answer while it is unfinished, but the moment that answer is a rule someone must obey, it belongs in the charter, skill or pattern that enforces it - and the blueprint's copy goes away. A blueprint is never a citation target: "the blueprint says" stops being true the day the blueprint is edited, and no gate can see it happen.
- **A feature nobody asked for, written as agreed.** It waits in `90-STATUS.md` until the owner answers.
- **Inventories**: lists of modules, skills, gates or other blueprints' statuses. Those live in the generated registry, and a hand-written copy is the one that rots first.
- **Law text presented as law.** Cite laws by number, with an exact quote of the charter's words if a reminder helps. Showing what a chartered artifact looks like is not restating - see "Showing the artifact" above - and the test is whether a reader could mistake the passage for the rule's home.
- **Another blueprint's progress.** Link to that blueprint's `90-STATUS.md`.
- **An index of itself.** Numbered files are self-ordering; a table of contents inside a blueprint folder is an inventory of the folder it sits in.

## Every folder

Every folder under `blueprints/` is held to this contract: the three required files, the topic-spec slots, the status line, the Assumes line, the section markers and the diagram rule. A folder missing a required file fails the gate.
