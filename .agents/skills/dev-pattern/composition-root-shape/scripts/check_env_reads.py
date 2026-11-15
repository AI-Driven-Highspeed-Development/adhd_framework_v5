#!/usr/bin/env python3
"""check_env_reads.py - the gate of the composition-root-shape pattern skill.

Walks every .py file under <repo>/modules/ and fails when code outside
modules/_entries/ reads the environment: os.environ, os.getenv, the same
names reached through an alias of os ('import os as o', 'o = os') or
imported from os, or anything imported from dotenv. An entry is found by its
location alone (module law 7); no marker inside a file exempts it. Such a
value belongs in instance config, or is a secret an entry reads and passes in.

Walking the real repo skips paths containing assets/fixtures; pointing the
gate at a fixture root checks it. Stdlib only; exit 0 = clean.

Usage: python3 check_env_reads.py <repo-root>
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

OS_NAMES = {"environ", "getenv", "environb", "getenvb"}
HINT = ("only an entry in modules/_entries/ reads the environment; put the value in instance "
        "config, or have the entry read it and pass it in")


def os_aliases(tree: ast.AST) -> set[str]:
    """Every name bound to the os module in this file, followed through plain
    assignments until nothing new appears."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "os" or alias.name.startswith("os."):
                    names.add(alias.asname or "os")
    grew = True
    while grew:
        grew = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Name) \
                    and node.value.id in names:
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id not in names:
                        names.add(target.id)
                        grew = True
    return names | {"os"}


def env_reads(tree: ast.AST) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    aliases = os_aliases(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in OS_NAMES \
                and isinstance(node.value, ast.Name) and node.value.id in aliases:
            hits.append((node.lineno, f"{node.value.id}.{node.attr}"))
        elif isinstance(node, ast.ImportFrom) and node.module == "os":
            for alias in node.names:
                if alias.name in OS_NAMES:
                    hits.append((node.lineno, f"from os import {alias.name}"))
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "dotenv":
            hits.append((node.lineno, f"from {node.module} import ..."))
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "dotenv":
                    hits.append((node.lineno, f"import {alias.name}"))
    return sorted(set(hits))


def is_entry(repo: Path, f: Path) -> bool:
    rel = f.relative_to(repo / "modules").parts
    return len(rel) == 2 and rel[0] == "_entries" and rel[1].startswith("e_")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    root = repo / "modules"
    violations: list[str] = []
    files = sorted(root.rglob("*.py")) if root.is_dir() else []
    walking_fixture = "assets/fixtures" in repo.as_posix()
    for f in files:
        rel = f.relative_to(repo).as_posix()
        if not walking_fixture and "assets/fixtures" in rel:
            continue
        if is_entry(repo, f):
            continue
        text = f.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            violations.append(f"FAIL parse {rel}:{e.lineno}: cannot parse - {e.msg}")
            continue
        for lineno, what in env_reads(tree):
            violations.append(f"FAIL env-read {rel}:{lineno}: {what} outside an entry - {HINT}")
    for line in violations:
        print(line)
    print(f"check_env_reads: scanned {len(files)} file(s) under modules/, {len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
