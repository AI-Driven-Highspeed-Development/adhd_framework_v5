#!/usr/bin/env python3
"""check_task_file.py - the gate of the task-file-format pattern skill.

A task file is a Markdown file named *.task.md. It opens with three lines -
`# Task (<type>): <name>`, `Repository: <path>`, `Worker: <name>` - and then
carries the slots of the type named on the first line, as level-two headings
in that type's order. There are three types, and each closes a kind of work:
`code edit` changes code in the checkout and is judged by a check;
`understanding` answers a read-only question whose every claim carries a file
and a line; `review` judges one finished artifact against its requirements
with clean context. Each type has its own slots and its own fixed sentences -
the sentences a brief must not lose, such as the conflict rule that stops a
worker resolving a contradiction by itself. The gate checks the slots of the
type named, their order, that each is filled, the fixed sentences word for
word, the pointers the file carries, and the placeholders; what the slots say
is review's job.

It walks *.task.md files: pointed at a file it checks that file, pointed at a
directory it checks every *.task.md below it. It skips paths containing
assets/fixtures and project/playground, the two trees the constitution exempts,
and checks a fixture tree when it is pointed at one directly.

FAIL labels:
  type-missing      line one is not `# Task (<type>): <name>`. The type comes
                    first because it decides the slots that follow: a reader
                    who has to reach the first heading to learn what kind of
                    task this is reads the boundary after the instructions.
  type-unknown      the type on line one is not one of code edit,
                    understanding, review. The set is closed: a fourth type
                    needs a template, a slot list and a rule, which is a
                    change to the framework, not to one task file.
  repository-missing  no `Repository:` line, its value is a placeholder left
                      from the template, or the path names no directory. Write
                      the absolute path of the checkout the subagent works in.
                      The value `.` means the directory that holds the task
                      file, so a fixture can point at files beside itself.
  worker-missing    no `Worker:` line, an empty one, or one still holding the
                    template placeholder. Write the name of the worker folder
                    this dispatch belongs to, the name the machine's `workers/`
                    folder holds.
                    Whether a worker folder of that name exists is not checked
                    here: the entry resolves the worker when it dispatches, and
                    stops before anything runs when there is none.
  slot-missing      one of the type's slot headings is absent. Add it; copy the
                    template for the type in `assets/templates/`.
  slot-order        the slot headings that are present sit in another order.
                    Move the slot; the subagent reads what it may touch first.
  slot-unknown      a level-two heading that is not a slot of the type named on
                    line one. A slot copied from another type is a brief aimed
                    at a different job: write the file from its type's template.
  slot-empty        a slot heading has no text under it. Write the slot, or say
                    in one sentence why it does not apply.
  fixed-sentence    a sentence the type fixes is missing from the slot that
                    holds it; the reason names the slot. The sentences are
                    copied word for word, so a paraphrase is a sentence the
                    next reader cannot trust to mean the same thing.
  pointer-missing   a code span in the file that looks like a path is not a
                    file under the repository. Fix the path, or create what it
                    points at before dispatching.
  placeholder       a `__PLACEHOLDER__` is left in the file outside code. Fill
                    it. A name inside a code span or a fenced block is code, so
                    `__init__.py` in backticks is not a placeholder.

WARN lines, which never fail a run:

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_task_file.py <repo-root|path-to-a-task-file>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_SEGMENTS = ("fixtures", "playground")

# The slots of a code edit: the seven slots every task file used to carry.
CODE_EDIT_SLOTS = (
    "## What you are and may touch",
    "## The change and why",
    "## Where the truth is",
    "## Design latitude and boundaries",
    "## Done means",
    "## When blocked",
    "## What to send back",
)
UNDERSTANDING_SLOTS = (
    "## What you are and may touch",
    "## The question and why",
    "## Where the truth is",
    "## Out of scope",
    "## What to send back",
)
REVIEW_SLOTS = (
    "## What you are and may touch",
    "## The artifact and its requirements",
    "## What to send back",
)

# Every slot of every type: a heading in this set belongs to the pattern, and
# a heading outside it is a section the pattern does not have.
ALL_SLOT_HEADINGS: frozenset[str] = frozenset(
    heading for slots in (CODE_EDIT_SLOTS, UNDERSTANDING_SLOTS, REVIEW_SLOTS) for heading in slots)

# The types, and the slots each one opens, in order.
TASK_TYPES: dict[str, tuple[str, ...]] = {
    "code edit": CODE_EDIT_SLOTS,
    "understanding": UNDERSTANDING_SLOTS,
    "review": REVIEW_SLOTS,
}

READ_ONLY = "You are read-only: you cannot edit, write or run anything."

# The sentences each type fixes, and the slot that holds each one.
FIXED_SENTENCES: dict[str, tuple[tuple[str, str], ...]] = {
    "code edit": (
        ("## When blocked",
         "If the check cannot pass without a change this task did not ask for, or two "
         "requirements contradict each other, call report_problem with both quoted, and stop. "
         "Never resolve a contradiction yourself."),
        ("## Done means", "Nothing else changes:"),
        ("## What to send back", "Any requirement you did not meet, named."),
    ),
    "understanding": (
        ("## What you are and may touch", READ_ONLY),
        ("## What to send back",
         "Every claim carries a file and a line; anything you could not confirm is named."),
    ),
    "review": (
        ("## What you are and may touch", READ_ONLY),
        ("## What to send back",
         "Verdict first, then each finding with a file and a line and the requirement it "
         "breaks, quoted."),
    ),
}


TYPE_LINE = re.compile(r"^#\s*Task\s*\(\s*(.*?)\s*\)\s*:\s*(\S.*?)\s*$")
REPO_LINE = re.compile(r"^Repository:\s*(.*)$")
WORKER_LINE = re.compile(r"^Worker:\s*(.*)$")
PLACEHOLDER = re.compile(r"__[^_\n][^_\n]*__")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
PATH_SUFFIX = re.compile(r"(?::\d+(?:-\d+)?)?(?:#\S*)?$")
KNOWN_EXTENSIONS = (".py", ".md", ".toml", ".json", ".yaml", ".yml", ".txt", ".html", ".css",
                    ".js", ".ts", ".tsx", ".jsx", ".sh", ".lock", ".csv", ".tsv", ".xml", ".rs",
                    ".go", ".java", ".c", ".h", ".cpp", ".rst", ".cfg", ".ini", ".env", ".tmpl")


def is_skipped(path: Path) -> bool:
    """A path holding one of the exempted folders - assets/fixtures under a
    skill, project/playground under the repo - in any position. Walking the
    real repo skips them; pointing the gate at one of them directly checks it,
    which is how a deliberately broken fixture is run without breaking the
    build it exists to test."""
    return any(segment in SKIP_SEGMENTS for segment in path.parts)


def heading_lines(lines: list[str]) -> list[tuple[int, str]]:
    """(line number, heading text) for `## ` headings found outside fenced code blocks."""
    out: list[tuple[int, str]] = []
    fenced = False
    for n, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if raw.startswith("## "):
            out.append((n, raw.strip()))
    return out


def outside_fences(lines: list[str]) -> list[tuple[int, str]]:
    """(line number, text) for the lines outside fenced code blocks. A quoted
    task file inside a task file is an illustration, not a slot or a line."""
    out: list[tuple[int, str]] = []
    fenced = False
    for n, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append((n, raw))
    return out


def body_end(lines: list[str], start: int, headings: list[tuple[int, str]]) -> int:
    """Line index where the section opening at `start` (0-based) ends: the
    next level-two heading after it, the fence that opens a code block inside
    it, or the end of the file."""
    for n, _ in headings:
        if n - 1 > start:
            return n - 1
    fenced = False
    for n, raw in enumerate(lines):
        if n <= start:
            continue
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            return n
    return len(lines)


def words(text: str) -> str:
    """The text with every run of whitespace, line breaks included, collapsed
    to one space. A fixed sentence is checked word for word; a prose slot
    that wraps the sentence across lines says the same words, so the line
    breaks are not part of what is compared."""
    return " ".join(text.split())


def looks_like_path(text: str) -> bool:
    """A code span that reads as a path: it has a slash, or ends in a known
    file extension, and holds no whitespace."""
    if not text or any(ch.isspace() for ch in text):
        return False
    if text.startswith(("http://", "https://", "<")):
        return False
    stripped = PATH_SUFFIX.sub("", text)
    if not stripped:
        return False
    if "/" in stripped:
        return True
    lowered = stripped.lower()
    return any(lowered.endswith(ext) for ext in KNOWN_EXTENSIONS)


def resolve_pointer(pointer: str, base: Path) -> Path:
    """A code span as a path, with any trailing `:line`, `:line-line` or
    `#fragment` removed. An absolute path is taken as it is."""
    text = PATH_SUFFIX.sub("", pointer.strip())
    if text.startswith("<"):
        return base
    if text.startswith("/"):
        return Path(text)
    return base / text.lstrip("/")


def first_line_value(lines: list[str], pattern: re.Pattern) -> tuple[int, str]:
    """(line number, value) of the first line outside a fenced block that the
    pattern matches; (0, "") when the file holds no such line."""
    for n, raw in outside_fences(lines):
        match = pattern.match(raw.strip())
        if match:
            return n, match.group(1).strip()
    return 0, ""


def check_opening(lines: list[str], rel: str, findings: list[str]) -> str | None:
    """The type named on line one, checked. The three opening lines come first
    and in order: what the task is, where it happens, who does it."""
    first = lines[0].strip() if lines else ""
    match = TYPE_LINE.match(first)
    task_type: str | None = None
    if not match:
        findings.append(f"FAIL type-missing {rel}:1: the file opens `{first}` - line one is "
                        f"`# Task (<type>): <name>`, where <type> is code edit, understanding "
                        f"or review")
    else:
        named = match.group(1).strip()
        if named not in TASK_TYPES:
            findings.append(f"FAIL type-unknown {rel}:1: `{named}` is not a task type - the three "
                            f"are {' '.join(sorted(TASK_TYPES))}; the slots, the template and the "
                            f"sentences this gate checks are written from that closed set, so "
                            f"name the type the brief is written for")
        else:
            task_type = named

    repo_line, repo_value = first_line_value(lines, REPO_LINE)
    if repo_line == 0:
        findings.append(f"FAIL repository-missing {rel}:1: no `Repository:` line - write the "
                        f"absolute path of the checkout the subagent works in, or `.` for the "
                        f"folder holding this file")
    elif not repo_value:
        findings.append(f"FAIL repository-missing {rel}:{repo_line}: the `Repository:` line names "
                        f"nothing - write the absolute path of the checkout, or `.` for the folder "
                        f"holding this file")
    elif PLACEHOLDER.search(repo_value):
        findings.append(f"FAIL repository-missing {rel}:{repo_line}: `Repository:` still holds the "
                        f"template placeholder {repo_value} - write the absolute path of the "
                        f"checkout, or `.` for the folder holding this file")

    worker_line, worker_value = first_line_value(lines, WORKER_LINE)
    if worker_line == 0:
        findings.append(f"FAIL worker-missing {rel}:1: no `Worker:` line - name the worker folder "
                        f"this dispatch belongs to, so the card the main agent reads is the card "
                        f"this brief was written from")
    elif not worker_value:
        findings.append(f"FAIL worker-missing {rel}:{worker_line}: the `Worker:` line names "
                        f"nothing - write the name of the worker folder, the name under the "
                        f"machine's `workers/` folder")
    elif PLACEHOLDER.search(worker_value):
        findings.append(f"FAIL worker-missing {rel}:{worker_line}: `Worker:` still holds the "
                        f"template placeholder {worker_value} - write the name of the worker "
                        f"folder this dispatch is filed under")
    return task_type


def resolve_base(path: Path, lines: list[str], rel: str, findings: list[str]) -> Path | None:
    """The directory the pointers in the file are read against, from the
    `Repository:` line. `.` is the folder holding the task file, so a fixture
    points at files beside itself."""
    repo_line, repo_value = first_line_value(lines, REPO_LINE)
    if repo_line == 0 or not repo_value or PLACEHOLDER.search(repo_value):
        return None
    if repo_value == ".":
        return path.parent
    candidate = Path(repo_value)
    if not candidate.is_absolute():
        candidate = (path.parent / repo_value).resolve()
    if candidate.is_dir():
        return candidate
    if candidate.exists():
        findings.append(f"FAIL repository-missing {rel}:{repo_line}: `Repository:` names "
                        f"{repo_value}, a file - write the directory of the checkout, not one "
                        f"file inside it")
    else:
        findings.append(f"FAIL repository-missing {rel}:{repo_line}: `Repository:` names "
                        f"{repo_value}, which is not a directory - write the absolute path of "
                        f"the checkout the subagent works in")
    return None


def check_worker(lines: list[str], rel: str, findings: list[str]) -> None:
    """The `Worker:` line is present, not empty and not the template's placeholder. Whether a worker
    folder of that name exists is the entry's question when it dispatches, not a shape of the brief."""
    worker_line, worker_value = first_line_value(lines, WORKER_LINE)
    if worker_line == 0 or not worker_value or PLACEHOLDER.search(worker_value):
        findings.append(f"FAIL worker-missing {rel}:{max(worker_line, 1)}: no `Worker:` line - write the name of "
                        f"the worker folder this dispatch belongs to, the name the machine's `workers/` folder holds")

def check_slots(lines: list[str], rel: str, task_type: str, findings: list[str]) -> None:
    """The slots of the type named on line one: present, in order, filled, and
    carrying the sentences the type fixes."""
    slots = TASK_TYPES[task_type]
    headings = heading_lines(lines)
    known = set(slots)
    found: dict[str, int] = {}
    for n, heading in headings:
        if heading in known:
            found.setdefault(heading, n)
        elif heading not in ALL_SLOT_HEADINGS:
            findings.append(f"FAIL slot-unknown {rel}:{n}: `{heading}` is not a slot of a "
                            f"{task_type} task - the slots of this type are "
                            f"{' · '.join(slots)}; write the file from the template for "
                            f"{task_type} in this pattern's assets/templates/")
        else:
            findings.append(f"FAIL slot-unknown {rel}:{n}: `{heading}` is a slot of another "
                            f"task type, not of a {task_type} task - the slots of this type are "
                            f"{' · '.join(slots)}; write the file from the template for "
                            f"{task_type} in this pattern's assets/templates/")

    ordered = [h for h in slots if h in found]
    positions = [found[h] for h in ordered]
    if positions != sorted(positions):
        first = ordered[positions.index(max(positions))]
        findings.append(f"FAIL slot-order {rel}:{found[first]}: `{first}` sits out of order - "
                        f"the slots of a {task_type} task run in the template's order, starting "
                        f"with what the subagent may touch")

    sentences: dict[str, tuple[str, ...]] = {}
    for heading, sentence in FIXED_SENTENCES[task_type]:
        sentences[heading] = sentences.get(heading, ()) + (sentence,)
    for heading in slots:
        if heading not in found:
            anchor = found.get(ordered[-1]) if ordered else 1
            findings.append(f"FAIL slot-missing {rel}:{anchor}: no `{heading}` heading - a "
                            f"{task_type} task has the slots "
                            f"{' · '.join(slots)}; add it, or copy the template for the type in "
                            f"this pattern's assets/ and fill every slot")
            continue
        start = found[heading] - 1
        end = body_end(lines, start, headings)
        body = lines[start + 1:end]
        if not any(line.strip() for line in body):
            findings.append(f"FAIL slot-empty {rel}:{found[heading]}: `{heading}` has no text "
                            f"under it - write the slot, or say in one sentence why it does not apply")
        text = words(" ".join(body))
        for fixed in sentences.get(heading, ()):
            if fixed not in text:
                findings.append(f"FAIL fixed-sentence {rel}:{found[heading]}: `{heading}` does not "
                                f"carry the sentence a {task_type} task fixes - write it word for "
                                f"word: {fixed}")
            elif fixed.endswith(":") and not text.split(fixed, 1)[1].strip()[:3]:
                findings.append(f"FAIL fixed-sentence {rel}:{found[heading]}: `{fixed}` is followed by "
                                "nothing - say what must stay true besides the check: a rule the code "
                                "keeps, a file that does not move, a number that stays the same")


def check_pointers(lines: list[str], rel: str, base: Path | None, findings: list[str]) -> None:
    """Every code span outside a fenced block that reads as a path, checked
    against the repository. A path a reader is told to open is a file to open,
    in any slot; the slot it sits in does not make it truer."""
    for n, raw in outside_fences(lines):
        for span in CODE_SPAN.findall(raw):
            if not looks_like_path(span):
                continue
            if base is None:
                findings.append(f"FAIL pointer-missing {rel}:{n}: `{span}` cannot be checked - "
                                f"write a real `Repository:` line first")
                continue
            target = resolve_pointer(span, base)
            if not target.exists():
                findings.append(f"FAIL pointer-missing {rel}:{n}: `{span}` is not a file under "
                                f"{base.as_posix()} - fix the path, or create what it points at "
                                f"before dispatching")


def check_task_file(path: Path, findings: list[str], notes: list[str]) -> None:
    rel = path.as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        findings.append(f"FAIL repository-missing {rel}:1: the file cannot be read ({error}) - "
                        f"make it readable UTF-8 text, or remove it from the task folder")
        return
    lines = text.splitlines()

    task_type = check_opening(lines, rel, findings)
    base = resolve_base(path, lines, rel, findings)
    check_worker(lines, rel, findings)

    if task_type is not None:
        check_slots(lines, rel, task_type, findings)

    check_pointers(lines, rel, base, findings)

    for n, raw in outside_fences(lines):
        for match in PLACEHOLDER.finditer(CODE_SPAN.sub("", raw)):
            findings.append(f"FAIL placeholder {rel}:{n}: {match.group(0)} is left in the file - "
                            f"fill it with the real text")


def walk_targets(root: Path) -> list[Path]:
    if root.is_file():
        return [root]
    targets: list[Path] = []
    if not root.is_dir():
        return targets
    for path in sorted(root.rglob("*.task.md")):
        if not path.is_file():
            continue
        if is_skipped(path.relative_to(root)):
            continue
        targets.append(path)
    return targets


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    root = Path(argv[1])
    if not root.exists():
        print(f"error: {root} does not exist")
        return 2
    targets = walk_targets(root)
    findings: list[str] = []
    notes: list[str] = []
    for path in targets:
        check_task_file(path, findings, notes)
    for line in findings:
        print(line)
    for line in notes:
        print(line)
    print(f"check_task_file: checked {len(targets)} task file(s), {len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
