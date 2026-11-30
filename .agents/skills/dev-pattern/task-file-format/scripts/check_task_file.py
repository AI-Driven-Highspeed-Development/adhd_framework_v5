#!/usr/bin/env python3
"""check_task_file.py - the gate of the task-file-format pattern skill.

A task file is a Markdown file named *.task.md: a title line `# Task: <name>`,
a `Repository:` line naming the checkout the subagent works in, and the seven
slot headings of the pattern in order. The gate checks the shape a script can
see and the pointers the third slot holds; what the slots say is review's job.

It walks *.task.md files: pointed at a file it checks that file, pointed at a
directory it checks every *.task.md below it. It skips paths containing
assets/fixtures and project/playground, the two trees the constitution exempts,
and checks a fixture tree when it is pointed at one directly.

FAIL labels:
  repository-missing  no `Repository:` line, its value is a placeholder left
                      from the template, or the path names no directory. Write
                      the absolute path of the checkout the subagent works in.
                      The value `.` means the directory that holds the task
                      file, so a fixture can point at files beside itself.
  slot-missing        one of the seven slot headings is absent. Add it; copy
                      the template `assets/task.md.tmpl`.
  slot-order          the slot headings that are present sit in another order.
                      Move the slot; the subagent reads what it may touch first.
  slot-empty          a slot heading has no text under it. Write the slot, or
                      say in one sentence why it does not apply.
  pointer-missing     a code span in the third slot that looks like a path is
                      not a file under the repository. Fix the path, or create
                      what it points at before dispatching.
  placeholder         a `__PLACEHOLDER__` is left in the file outside code. Fill it.
                      A name inside a code span or a fenced block is code, so
                      `__init__.py` in backticks is not a placeholder.

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_task_file.py <repo-root|path-to-a-task-file>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKIP_SEGMENTS = ("fixtures", "playground")

SLOT_HEADINGS = (
    "## What you are and may touch",
    "## The change and why",
    "## Where the truth is",
    "## Design latitude and boundaries",
    "## Done means",
    "## When blocked",
    "## What to send back",
)
THIRD_SLOT = SLOT_HEADINGS[2]

REPO_LINE = re.compile(r"^Repository:\s*(.*)$")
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


def check_task_file(path: Path, findings: list[str]) -> None:
    rel = path.as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        findings.append(f"FAIL repository-missing {rel}:1: the file cannot be read ({error}) - "
                        f"make it readable UTF-8 text, or remove it from the task folder")
        return
    lines = text.splitlines()

    repo_value = None
    repo_line = 0
    for n, raw in outside_fences(lines):
        match = REPO_LINE.match(raw.strip())
        if match:
            repo_value = match.group(1).strip()
            repo_line = n
            break
    base: Path | None = None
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
    elif repo_value == ".":
        base = path.parent
    else:
        candidate = Path(repo_value)
        if not candidate.is_absolute():
            candidate = (path.parent / repo_value).resolve()
        if candidate.is_dir():
            base = candidate
        elif candidate.exists():
            findings.append(f"FAIL repository-missing {rel}:{repo_line}: `Repository:` names "
                            f"{repo_value}, a file - write the directory of the checkout, not one "
                            f"file inside it")
        else:
            findings.append(f"FAIL repository-missing {rel}:{repo_line}: `Repository:` names "
                            f"{repo_value}, which is not a directory - write the absolute path of "
                            f"the checkout the subagent works in")

    headings = heading_lines(lines)
    found: dict[str, int] = {}
    for n, heading in headings:
        if heading in SLOT_HEADINGS:
            found.setdefault(heading, n)

    ordered = [h for h in SLOT_HEADINGS if h in found]
    positions = [found[h] for h in ordered]
    if positions != sorted(positions):
        first = ordered[positions.index(max(positions))]
        findings.append(f"FAIL slot-order {rel}:{found[first]}: `{first}` sits out of order - "
                        f"the seven slots run in the template's order, starting with what the "
                        f"subagent may touch")

    for heading in SLOT_HEADINGS:
        if heading not in found:
            anchor = found.get(ordered[-1]) if ordered else 1
            findings.append(f"FAIL slot-missing {rel}:{anchor}: no `{heading}` heading - add it, "
                            f"or copy the template in this pattern's assets/ and fill every slot")
            continue
        start = found[heading] - 1
        end = body_end(lines, start, headings)
        body = lines[start + 1:end]
        if not any(line.strip() for line in body):
            findings.append(f"FAIL slot-empty {rel}:{found[heading]}: `{heading}` has no text "
                            f"under it - write the slot, or say in one sentence why it does not apply")

    if THIRD_SLOT in found:
        start = found[THIRD_SLOT] - 1
        end = body_end(lines, start, headings)
        fenced = False
        for n in range(start + 1, end):
            raw = lines[n]
            if raw.lstrip().startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for span in CODE_SPAN.findall(raw):
                if not looks_like_path(span):
                    continue
                pointer = PATH_SUFFIX.sub("", span.strip())
                if base is None:
                    findings.append(f"FAIL pointer-missing {rel}:{n + 1}: `{span}` cannot be "
                                    f"checked - write a real `Repository:` line first")
                    continue
                target = resolve_pointer(span, base)
                if not target.exists():
                    findings.append(f"FAIL pointer-missing {rel}:{n + 1}: `{span}` is not a file "
                                    f"under {base} - fix the path, or create what it points at "
                                    f"before dispatching")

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
    for path in targets:
        check_task_file(path, findings)
    for line in findings:
        print(line)
    print(f"check_task_file: checked {len(targets)} task file(s), {len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
