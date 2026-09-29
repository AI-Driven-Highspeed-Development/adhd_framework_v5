#!/usr/bin/env python3
"""generate_gitignore.py - writes the framework block of the root .gitignore.

The block is copied from the seed the gitignore-format pattern skill ships
(assets/framework-block.gitignore), between the marker lines the seed
carries. Everything outside the markers belongs to the project and is kept,
except a line that repeats an entry of the block, which is dropped and
reported, since the block already ignores it.

With no block present, the block is written at the top of the file. A file
holding only one marker, or more than one block, is not rewritten: which
lines the project meant to keep cannot be told, so the script fails and
names the problem.

--check compares the committed file with what --write would produce and
exits 1 when they differ; the commit hook runs this mode.

Stdlib only; exit 0 = fresh or written, 1 = stale or unreadable, 2 = usage.

Usage: python3 generate_gitignore.py <repo-root> --write|--check
"""
from __future__ import annotations

import sys
from pathlib import Path

SEED = ".agents/skills/dev-pattern/gitignore-format/assets/framework-block.gitignore"
OPEN = "# >>> adhd:gitignore"
CLOSE = "# <<< adhd:gitignore"


def render(current: str, seed: str) -> tuple[str, list[str]]:
    """The file --write would produce, plus a note per dropped line. Raises
    ValueError when the markers in the current file cannot be read."""
    block = seed.strip("\n").splitlines()
    entries = {ln.strip() for ln in block if ln.strip() and not ln.startswith("#")}
    lines = current.splitlines()
    opens = [i for i, ln in enumerate(lines) if ln.startswith(OPEN)]
    closes = [i for i, ln in enumerate(lines) if ln.startswith(CLOSE)]
    if len(opens) > 1 or len(closes) > 1:
        raise ValueError("more than one framework block")
    if len(opens) != len(closes):
        raise ValueError("an opening or closing marker without its pair")
    if opens and closes[0] < opens[0]:
        raise ValueError("the closing marker comes before the opening one")
    if opens:
        before, after = lines[:opens[0]], lines[closes[0] + 1:]
    else:
        before, after = [], lines
    notes: list[str] = []
    kept_before, kept_after = [], []
    for src, dst in ((before, kept_before), (after, kept_after)):
        for ln in src:
            if ln.strip() in entries:
                notes.append(f"dropped '{ln.strip()}' outside the block - the block already ignores it")
            else:
                dst.append(ln)
    while kept_after and not kept_after[0].strip():
        kept_after.pop(0)
    out = kept_before + block + ([""] + kept_after if kept_after else [])
    return "\n".join(out) + "\n", notes


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in ("--write", "--check"):
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    mode = argv[2]
    seed_path = repo / SEED
    if not seed_path.is_file():
        print(f"FAIL seed {SEED}: the framework block's seed is missing")
        return 1
    target = repo / ".gitignore"
    current = target.read_text(encoding="utf-8") if target.is_file() else ""
    try:
        wanted, notes = render(current, seed_path.read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"FAIL markers .gitignore: {e} - fix the marker lines by hand, then run --write again")
        return 1
    if mode == "--check":
        if wanted != current:
            print("FAIL stale .gitignore: the framework block differs from the seed, is missing, "
                  "or a line outside it repeats a block entry - run generate_gitignore.py . --write")
            return 1
        print("generate_gitignore: .gitignore is fresh")
        return 0
    for note in notes:
        print(note)
    if wanted == current:
        print("generate_gitignore: .gitignore already fresh, nothing written")
        return 0
    target.write_text(wanted, encoding="utf-8")
    print("generate_gitignore: wrote .gitignore")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
