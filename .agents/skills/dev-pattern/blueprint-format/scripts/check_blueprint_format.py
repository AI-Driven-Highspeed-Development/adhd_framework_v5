#!/usr/bin/env python3
"""check_blueprint_format.py - the gate of the blueprint-format pattern skill.

Walks `blueprints/` and fails when a blueprint breaks the format contract at
.agents/skills/dev-pattern/blueprint-format/references/blueprint-format.md:

1. Status lines: one bare lifecycle word from draft|active|built|
   superseded|abandoned, no trailing prose. The registry projects these
   lines verbatim.
2. File slots: every file is `00-VISION.md`, `01-ARCHITECTURE.md`,
   `90-STATUS.md`, or a lowercase-hyphen topic spec numbered 10 to 79.
   Every other name is illegal rather than reserved, which is what stops
   an unused number being colonised by a second copy of something.
3. Blueprint folder shape: the three required files exist, and every file
   carries an `Assumes:` line near its top.
4. Section markers: a `##`/`###` heading opening with a non-ASCII glyph
   uses one from the contract's closed set, and no marker appears anywhere
   but as the first character of a heading.
5. Diagrams: a mermaid node id containing `/` claims to be an artifact
   path and must resolve on disk. Ordinary alphanumeric ids are aliases
   declared in the surrounding text and are not checked.

And it warns, without failing, about four shapes. Two are prose too long
to read comfortably, in a repo that forbids hand-made line breaks: a
paragraph over 450 characters, and more than three consecutive paragraphs in one section
with no bullet, table, diagram or sub-heading between them. The third is a
file of several sections that shows nothing at all - no tree, no excerpt,
no diagram - which is the state the contract's "Showing the artifact"
section exists to prevent. `00-VISION.md` is exempt from that warning,
because the contract forbids drawings there and puts them in
`01-ARCHITECTURE.md`; warning the vision file would push authors to break
that split. The fourth is a drawn tree past 80 columns,
which wraps in a narrow viewport and loses the alignment carrying its
meaning; only blocks drawn with tree glyphs are measured, so a quoted file
is never pressured into being reflowed. Some arguments really do need four
paragraphs and a short file may have nothing to show, so these are
warnings; a file collecting them is a file nobody reads twice.

A decided question is blueprint content, held in a decision section until its
rule reaches the charter, skill or pattern that enforces it. There is no
store of past decisions to cite, so nothing here resolves a `D<n>` id.

Every folder under blueprints/ is held to all of the above. A folder that
is missing a required file fails; there is no older shape the gate skips.

Usage: python3 check_blueprint_format.py <repo-root>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

STATUS_VALUES = ("draft", "active", "built", "superseded", "abandoned")
STATUS_ANY_RE = re.compile(r"^Status:.*$", re.M)
STATUS_OK_RE = re.compile(r"^Status: (?:" + "|".join(STATUS_VALUES) + r")$")
# The closed marker set, in the contract's table order. Two of the seven
# carry U+FE0F, so a marker is matched as base glyph plus optional selector.
MARKERS = ("\U0001f3af", "\U0001f9e9", "\u2696\ufe0f", "\U0001f528", "\U0001f4ca", "\u26a0\ufe0f", "\U0001f6ab")
MARKER_BASES = {m[0] for m in MARKERS}
MARKER_RE = re.compile("(?:" + "|".join(re.escape(m[0]) for m in MARKERS) + ")\ufe0f?")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE_RE = re.compile(r"^\s*```\s*([A-Za-z]*)")
# Mermaid label bodies hold prose, so they are stripped before node ids are
# read out of what is left.
MERMAID_LABEL_RE = re.compile(r"\"[^\"]*\"|\[[^\]]*\]|\([^)]*\)|\{[^}]*\}|\|[^|]*\|")
MERMAID_TOKEN_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]*")
ASSUMES_HEAD_LINES = 12
CORE_FILES = ("00-VISION.md", "01-ARCHITECTURE.md", "90-STATUS.md")
SPEC_RE = re.compile(r"^([1-7]\d)-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
STUBS_DIR = "stubs"
STUBS_RETIRED_STATUSES = ("built", "superseded", "abandoned")
MARKER_HINT = " ".join(MARKERS)
# A "paragraph" for the long-prose warnings: a line that is none of the
# structures a reader can scan.
STRUCTURE_RE = re.compile(r"^\s*(#{1,6}\s|[-*+]\s|\d+\.\s|\||>|\[!)")
META_RE = re.compile(r"^(Status:|Assumes:)")
MAX_PARAGRAPH_CHARS = 450
MAX_PARAGRAPH_RUN = 3
# A file with this many sections is past the point where showing nothing is
# plausibly just brevity. Two files are exempt. 90-STATUS is progress and a
# tree there is decoration. 00-VISION is forbidden from drawings by the
# contract: trees, formats and diagrams belong in 01-ARCHITECTURE, so warning
# a vision file for having none pushes it to break that split.
MIN_SECTIONS_FOR_SHOWING = 3
SHOWING_EXEMPT = ("00-VISION.md", "90-STATUS.md")
# Only blocks drawn with these are measured. A tree carries meaning in its
# alignment, so wrapping destroys it; a quoted file does not, and reflowing a
# quotation to fit would stop it being evidence.
MAX_TREE_LINE_CHARS = 80
TREE_GLYPHS = "\u251c\u2502\u2514"


def blueprint_dirs(repo: Path) -> list[Path]:
    blueprints = repo / "blueprints"
    return sorted(p for p in blueprints.iterdir() if p.is_dir()) if blueprints.is_dir() else []


def blueprint_files(repo: Path) -> list[Path]:
    files: list[Path] = []
    for folder in blueprint_dirs(repo):
        files.extend(sorted(p for p in folder.iterdir() if p.is_file() and p.suffix == ".md"))
    return files


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Numbered lines outside fenced code blocks - a fenced example is a
    quotation, not prose, so a marker inside one is not marker misuse."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            out.append((n, line))
    return out


def mermaid_blocks(text: str) -> list[tuple[int, str]]:
    out, inside = [], False
    for n, line in enumerate(text.splitlines(), 1):
        m = FENCE_RE.match(line)
        if m:
            inside = m.group(1).lower() == "mermaid" if not inside else False
            continue
        if inside:
            out.append((n, line))
    return out


PLACEHOLDER_RE = re.compile(r"(?<![\w`])__[A-Z][^\n]*?__(?![\w`])")


def leftover_placeholders(text: str) -> list[tuple[int, str]]:
    """Template placeholders - double underscores around text opening with a
    capital letter - left outside fenced code and inline code."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out += [(n, m.group(0)) for m in PLACEHOLDER_RE.finditer(re.sub(r"`[^`]*`", "", line))]
    return out


def check_status_line(repo: Path, f: Path, violations: list[str]) -> None:
    rel = f.relative_to(repo)
    found = STATUS_ANY_RE.search(f.read_text(encoding="utf-8"))
    if not found:
        violations.append(f"FAIL status {rel}: no 'Status:' line - the registry projects every blueprint's "
                          f"lifecycle state from this line, so a blueprint without one is a blueprint nothing can "
                          f"report the state of")
        return
    if not STATUS_OK_RE.match(found.group(0).rstrip()):
        violations.append(f"FAIL status {rel}: {found.group(0).strip()!r} is not one bare word from "
                          f"{'|'.join(STATUS_VALUES)} - the registry projects this line verbatim, so "
                          f"narrative here becomes narrative in REGISTRY.md where no gate can see "
                          f"it rot; progress belongs in 90-STATUS.md and the reason in the prose below")


def check_slots(repo: Path, folder: Path, violations: list[str]) -> None:
    for item in sorted(folder.iterdir()):
        if item.is_dir():
            if item.name == STUBS_DIR:
                continue
            violations.append(f"FAIL slot {item.relative_to(repo)}: not a legal blueprint subdirectory - "
                              f"only '{STUBS_DIR}/' is allowed inside a blueprint folder for design-stage "
                              f"interface stubs")
            continue
        if item.name in CORE_FILES or SPEC_RE.match(item.name):
            continue
        violations.append(f"FAIL slot {item.relative_to(repo)}: not a legal blueprint filename - the slots are "
                          f"{', '.join(CORE_FILES)}, lowercase topic specs numbered 10 to 79, and an optional "
                          f"'{STUBS_DIR}/' subfolder for interface stubs. Every other name is illegal rather "
                          f"than free, which is what keeps an unused slot from being filled by a second copy "
                          f"of something that already has a home")


def check_stubs_lifecycle(repo: Path, folder: Path, warnings: list[str]) -> None:
    stubs = folder / STUBS_DIR
    if not stubs.is_dir():
        return
    if not any(p.is_file() for p in stubs.rglob("*")):
        return
    status_file = folder / "90-STATUS.md"
    if not status_file.is_file():
        return
    found = STATUS_ANY_RE.search(status_file.read_text(encoding="utf-8"))
    if not found:
        return
    status = found.group(0).split(":", 1)[1].strip()
    if status in STUBS_RETIRED_STATUSES:
        warnings.append(f"WARN stubs {stubs.relative_to(repo)}: blueprint status is {status!r} but "
                        f"'{STUBS_DIR}/' still holds ungraduated file(s) - move them into modules/ or "
                        f"remove '{STUBS_DIR}/' before retiring")


def check_core_files(repo: Path, folder: Path, violations: list[str]) -> None:
    for name in CORE_FILES:
        if not (folder / name).is_file():
            violations.append(f"FAIL core-file {folder.relative_to(repo)}: {name} is missing - the format "
                              f"splits a blueprint by how often its content changes (the vision and the shape "
                              f"are not edited once written, progress changes freely), and dropping one "
                              f"file puts its content back in a file that changes at the wrong rate")


def check_assumes(repo: Path, f: Path, violations: list[str]) -> None:
    head = f.read_text(encoding="utf-8").splitlines()[:ASSUMES_HEAD_LINES]
    if not any(line.startswith("Assumes:") for line in head):
        violations.append(f"FAIL assumes {f.relative_to(repo)}: no 'Assumes:' line in the first "
                          f"{ASSUMES_HEAD_LINES} lines - an author who never enumerates the reader's "
                          f"prerequisites cannot notice that they assumed their own context, which is "
                          f"how a blueprint ends up readable only to the person who wrote it")


def check_markers(repo: Path, f: Path, violations: list[str]) -> None:
    rel = f.relative_to(repo)
    for n, line in prose_lines(f.read_text(encoding="utf-8")):
        h = HEADING_RE.match(line)
        text = h.group(2) if h else ""
        lead = MARKER_RE.match(text)
        if h and text[:1] and not text[:1].isascii() and not lead:
            violations.append(f"FAIL marker {rel}:{n}: heading opens with {text[:1]!r}, which is not in "
                              f"the closed set ({MARKER_HINT}) - a marker is a type tag only while it "
                              f"means the same thing every time, and an off-table glyph is decoration "
                              f"that teaches the reader the shapes carry no information")
        rest = text[lead.end():] if lead else line
        if any(ch in MARKER_BASES for ch in rest):
            violations.append(f"FAIL marker {rel}:{n}: a marker appears somewhere other than as the first "
                              f"character of a heading - markers are what let an agent collect every "
                              f"decision section in the repo by grepping '^## {MARKERS[2]}', and one "
                              f"loose in prose or trailing a heading makes that grep lie")


def check_long_prose(repo: Path, f: Path, warnings: list[str]) -> None:
    """The two shapes of prose too long to read comfortably. Warnings, never
    failures."""
    rel = f.relative_to(repo)
    run, run_start = 0, 0
    for n, line in prose_lines(f.read_text(encoding="utf-8")):
        stripped = line.strip()
        if not stripped:
            continue
        if STRUCTURE_RE.match(line) or META_RE.match(stripped):
            run = 0
            continue
        run += 1
        if run == 1:
            run_start = n
        if len(stripped) > MAX_PARAGRAPH_CHARS:
            warnings.append(f"WARN long-prose {rel}:{n}: paragraph runs {len(stripped)} characters, over the "
                            f"{MAX_PARAGRAPH_CHARS}-character mark - break the points out as bullets, or "
                            f"move the detail into a topic spec")
        if run == MAX_PARAGRAPH_RUN + 1:
            warnings.append(f"WARN long-prose {rel}:{run_start}: {run} consecutive paragraphs with no "
                            f"bullet, table, diagram or sub-heading between them - a human loses their "
                            f"place in it, and it is no denser for an agent")


def check_showing(repo: Path, f: Path, warnings: list[str]) -> None:
    """A file of several sections that never shows anything. Warning, never a
    failure, and deliberately crude: it cannot tell a useful tree from
    a token diagram, so it detects only the state of having shown nothing at
    all. The contract's "Showing the artifact" rules carry the rest, enforced
    by review."""
    if f.name in SHOWING_EXEMPT:
        return
    text = f.read_text(encoding="utf-8")
    if sum(1 for line in text.splitlines() if FENCE_RE.match(line)) // 2:
        return
    sections = 0
    for _, line in prose_lines(text):
        h = HEADING_RE.match(line)
        if h and len(h.group(1)) in (2, 3):
            sections += 1
    if sections >= MIN_SECTIONS_FOR_SHOWING:
        warnings.append(f"WARN showing {f.relative_to(repo)}: {sections} sections and nothing shown - no "
                        f"tree, no excerpt, no diagram. A blueprint names things that will exist on disk, and "
                        f"a reader handed a name cannot picture the thing; show each artifact once, at "
                        f"the smallest size that carries its shape")


def check_tree_width(repo: Path, f: Path, warnings: list[str]) -> None:
    """A drawn tree wider than the viewport wraps, and a wrapped tree has lost
    the alignment that was carrying its meaning. Warning, never a failure, and
    scoped to blocks containing tree glyphs so that a faithful excerpt of a real
    file is never pressured into being reflowed."""
    rel = f.relative_to(repo)
    inside, start, block = False, 0, []
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE_RE.match(line):
            if inside:
                if any(g in "".join(block) for g in TREE_GLYPHS):
                    widest = max((len(x) for x in block), default=0)
                    if widest > MAX_TREE_LINE_CHARS:
                        warnings.append(f"WARN tree-width {rel}:{start}: drawn block runs {widest} "
                                        f"columns, over {MAX_TREE_LINE_CHARS} - a tree carries its "
                                        f"meaning in its alignment, so a reader whose viewport is "
                                        f"narrower gets it wrapped into rubble. Move what does not "
                                        f"fit out of the comment column and into a bullet below")
                block = []
            else:
                start = n
            inside = not inside
            continue
        if inside:
            block.append(line)


def check_diagrams(repo: Path, f: Path, violations: list[str]) -> None:
    rel = f.relative_to(repo)
    for n, line in mermaid_blocks(f.read_text(encoding="utf-8")):
        for token in MERMAID_TOKEN_RE.findall(MERMAID_LABEL_RE.sub(" ", line)):
            if "/" in token:
                path = token.rstrip("/")
                if (repo / path).exists() or (repo / f"{path}.md").exists():
                    continue
                violations.append(f"FAIL diagram {rel}:{n}: mermaid node id {token!r} looks like an "
                                  f"artifact path and resolves to nothing on disk - diagram rot is "
                                  f"labels drifting from the things they describe, and that is checkable "
                                  f"only while the ids are real artifact ids")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    violations: list[str] = []
    warnings: list[str] = []
    files = blueprint_files(repo)
    folders = blueprint_dirs(repo)
    for f in files:
        check_status_line(repo, f, violations)
    for folder in folders:
        check_slots(repo, folder, violations)
        check_core_files(repo, folder, violations)
        check_stubs_lifecycle(repo, folder, warnings)
        for f in sorted(folder.glob("*.md")):
            check_assumes(repo, f, violations)
            for n, ph in leftover_placeholders(f.read_text(encoding="utf-8")):
                violations.append(f"FAIL placeholder {f.relative_to(repo)}:{n}: template placeholder "
                                  f"{ph} left in - replace it with the real content")
            check_markers(repo, f, violations)
            check_diagrams(repo, f, violations)
            check_long_prose(repo, f, warnings)
            check_showing(repo, f, warnings)
            check_tree_width(repo, f, warnings)
    for line in warnings + violations:
        print(line)
    print(f"check_blueprint_format: scanned {len(files)} blueprint file(s) across {len(folders)} blueprint folder(s), "
          f"{len(violations)} violation(s), {len(warnings)} warning(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
