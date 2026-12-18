---
name: citation-format
description: >
  How does an agent-facing file point at a rule, a file or a check so that
  the pointer fails loudly when its target changes? Use when writing or
  reviewing a link, a law citation, a quote of the root charter or a skill
  name in any AGENTS.md, SKILL.md, skills references file or blueprint - or when a rule seems worth repeating in a
  second file.
metadata:
  category: dev-pattern
  version: "3"
  requires: ""
  gates: check_cif_references
  applies-to: "AGENTS.md, modules/**/AGENTS.md, .agents/skills/**, blueprints/**"
---

# Citation format

## When
Any sentence in a charter, a skill, a skills references file or a blueprint that points somewhere else: to a law, to a section of the root charter, to another file, to a skill, or to the gate that proves a skill's work. The rule this pattern implements is the root charter's "Cite, never restate" (Part I, Operating discipline); this pattern shows the forms a citation takes and which of them a script can follow.

## The way
Point by an ID that does not change when wording does, and link it where a link is possible. Real lines from this repo:

```markdown
Neither imports the other (module law 3): either a binding joins them, or one becomes the other's parent.
The laws themselves are stated once in the [root charter](../../../../AGENTS.md), Part I, section The module system.
Its shape is [composition-root-shape](../composition-root-shape/).
```

- **A law** is cited by its number - "law 3", "module law 3" - and a reminder of its wording is an exact quote of the charter in quotation marks, beside the attribution. A retired law keeps its number in the charter and is never cited from a charter or a skill; cite the law that replaced it.
- **A charter rule** is cited by its section name in the root charter, with an exact quote when the words matter.
- **A file** is a relative markdown link to it.
- **A path in backticks inside a skill** names a file or folder the framework ships, or is written as a pattern such as `modules/_entries/e_<name>.py`. Every project gets a copy of the skills, so a path only one project has breaks in all the others.
- **A skill** is cited by its name; a pattern skill's name is also listed in `requires` or linked, as skill-format's contract requires.
- **A gate** a skill relies on is named in its `metadata.gates` by the script's file stem; what that name must resolve to is skill-format's contract, checked there.
- **No permanent store of past decisions.** A decided question lives in its blueprint until its rule lands, then in the rule; nothing cites a `decisions/` entry.
- Outside these files - commit messages, human-facing documents, and `README.md` - restating freely is right, and this pattern does not apply. `README.md` is never gate-checked and must never point into CIF files or `REGISTRY.md`, because an unchecked link rots invisibly and competes with the generated index.

## Smells
Caught by `check_cif_references`, each as a FAIL line naming the file:

- `link` - a relative link whose target does not exist. Update the link to where the file went, or restore the file; never delete the link to silence the gate.
- `law-cite` - a law number past the number of laws the charter numbers, or, outside blueprints, a law the charter marks retired. Law numbers are permanent once assigned.
- `charter-quote` - quoted text attributed to the charter that is not a verbatim excerpt of it. The charter's wording changed and this file quoted the old text: update the quote in the change that changed the wording.
- `decision-store` - a `decisions/` directory, or a citation into one.
- `path` - a repository path in backticks in a skill that does not exist. Write the pattern instead of one project's file, or quote a file the skill ships in its `assets/`.

Review's job:

- A rule restated in a second file instead of cited - the restatement is a second copy that goes stale and is still obeyed.
- A quote woven across sentences without an attribution on the same line, which the script cannot see.
- A path written in prose without link syntax or backticks, or in backticks outside a skill, which nothing follows.
- A citation to another skill's step number, which renumbers when the procedure is edited.

## Related
- [skill-format](../skill-format/) - the rules for naming a pattern skill inside another skill and for what a `metadata.gates` entry must resolve to, checked by that pattern's gates.

## Coverage
`check_cif_references` walks the root charter, every module charter, every `SKILL.md`, every skills `references/` file and every file under `blueprints/`: markdown link targets, law-number citations, charter quotes, and any sign of a decision store; in skills only, repository paths in backticks outside fenced code, skipping any written as a pattern and the bare layout folders the charter draws. Only on-disk links are checked - http(s) links are not followed, since gates have no network - and links inside fenced code blocks are checked like any other. Charter-quote detection is line-scoped. README.md and REGISTRY.md are out of scope by constitution. When a law's canonical text changes, grep its number across the repository and review every occurrence; the script catches only quotes, not paraphrases.

## DONE means
- `python3 .agents/skills/dev-pattern/citation-format/scripts/check_cif_references.py .` exits 0 with the scanned-files count in its summary line, and
- the diff shows none of the review-only Smells, and any law-text change that fired charter-quote failures has its grep noted in the commit message.
