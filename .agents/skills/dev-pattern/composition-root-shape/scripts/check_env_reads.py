#!/usr/bin/env python3
"""check_env_reads.py - the gate of the composition-root-shape pattern skill.

Walks every .py file under <repo>/modules/ and fails when code that is not a
composition root (a file marked '# adhd:composition-root') reads the
environment: os.environ, os.getenv, names imported from os for that purpose,
or anything imported from dotenv. Such a value belongs in the module's
instance config, or is a secret the composition root reads and passes in.

Walking the real repo skips paths containing assets/fixtures; pointing the
gate at a fixture root checks it. Stdlib only; exit 0 = clean.

Usage: python3 check_env_reads.py <repo-root>
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT_MARK = re.compile(r"^#\s*adhd:composition-root\b", re.M)
OS_NAMES = {"environ", "getenv", "environb", "getenvb"}
HINT = ("only the composition root reads the environment; put the value in the module's "
        "instance config, or have the composition root read it and pass it in")


def env_reads(tree: ast.AST) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in OS_NAMES \
                and isinstance(node.value, ast.Name) and node.value.id == "os":
            hits.append((node.lineno, f"os.{node.attr}"))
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
        text = f.read_text(encoding="utf-8")
        if ROOT_MARK.search(text):
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            violations.append(f"FAIL parse {rel}:{e.lineno}: cannot parse - {e.msg}")
            continue
        for lineno, what in env_reads(tree):
            violations.append(f"FAIL env-read {rel}:{lineno}: {what} outside a composition root - {HINT}")
    for line in violations:
        print(line)
    print(f"check_env_reads: scanned {len(files)} file(s) under modules/, {len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
