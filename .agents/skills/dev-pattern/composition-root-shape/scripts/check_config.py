#!/usr/bin/env python3
"""check_config.py - the gate of the composition-root-shape pattern skill for
the files an entry reads: instance config and .env.example.

Instance config, every file under <repo>/project/config/:
- config-name: the file is <module_path>.toml for a module that exists, or
  _entries/e_<name>.toml for an entry that exists (dotfiles and README.md are
  left alone);
- config-parse: it is valid TOML;
- config-header: its first line is a comment;
- config-flat: it has no tables - keys sit at the top level;
- config-comment: every group of key lines has a comment line directly above;
- config-secret: no key name has a part such as key, token, secret or
  password - a secret belongs in .env, since this file is committed.

.env.example at the repository root, when it exists or is needed:
- env-line: every line is blank, a comment, or NAME=value;
- env-comment: every group of NAME= lines has a comment line directly above;
- env-secret: a secret-looking name has an empty or placeholder value
  (<...>, or a value containing replace-me);
- env-missing: every environment name an entry reads appears,
  as NAME= or, for an optional override, commented out as '# NAME='.
  A name counts as read when it is a string literal passed to os.environ.get,
  os.getenv, os.environ[...] or 'in os.environ'; a key of a dict literal whose
  keys are all upper-case names (the override table); or a string literal
  passed to a function in the same file that reads os.environ with its
  parameter.

Walking the real repo skips paths containing assets/fixtures.

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_config.py <repo-root>
"""
from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

KEY_LINE = re.compile(r"^\s*[A-Za-z0-9_\-\"']+\s*=")
ENV_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
ENV_COMMENTED = re.compile(r"^#\s*([A-Z_][A-Z0-9_]*)=")
ENV_NAME = re.compile(r"^[A-Z][A-Z0-9_]*[A-Z0-9]$")
SECRET_PARTS = {"key", "apikey", "token", "secret", "password", "passwd", "credential",
                "credentials"}


def secret_like(name: str) -> bool:
    return any(p in SECRET_PARTS for p in re.split(r"[_\-]", name.lower()))


def uncommented_groups(lines: list[str], is_entry) -> list[int]:
    """Line numbers (1-based) of entries opening a group with no comment right above."""
    def is_comment(line: str) -> bool:
        return line.lstrip().startswith("#")

    out = []
    for i, line in enumerate(lines):
        if not is_entry(line):
            continue
        j = i - 1  # step over continuation lines of a value spanning several lines
        while j >= 0 and lines[j].strip() and not is_comment(lines[j]) and not is_entry(lines[j]):
            j -= 1
        if j < 0 or not (is_comment(lines[j]) or is_entry(lines[j])):
            out.append(i + 1)
    return out


def check_instance_config(repo: Path, v: list[str]) -> int:
    cfg_dir = repo / "project" / "config"
    if not cfg_dir.is_dir():
        return 0
    files = sorted(p for p in cfg_dir.rglob("*") if p.is_file())
    for f in files:
        rel = f.relative_to(repo).as_posix()
        if f.name.startswith(".") or f.name == "README.md":
            continue
        module = f.relative_to(cfg_dir).with_suffix("")
        exists = (repo / "modules" / module).is_dir() or (
            module.parts[0] == "_entries" and len(module.parts) == 2
            and (repo / "modules" / module).with_suffix(".py").is_file())
        if f.suffix != ".toml" or not exists:
            v.append(f"FAIL config-name {rel}: instance config is project/config/<module_path>.toml "
                     f"for a module or entry that exists, and modules/{module.as_posix()} is neither")
            continue
        text = f.read_text(encoding="utf-8")
        try:
            data = tomllib.loads(text)
        except tomllib.TOMLDecodeError as e:
            v.append(f"FAIL config-parse {rel}: not valid TOML - {e}")
            continue
        lines = text.splitlines()
        if not lines or not lines[0].startswith("#"):
            v.append(f"FAIL config-header {rel}:1: the first line is a comment saying what this "
                     f"file configures and that it holds no secrets")
        for key, value in data.items():
            if isinstance(value, dict):
                v.append(f"FAIL config-flat {rel}: '{key}' is a table - keys sit at the top level, "
                         f"so each is one value the entry hands over")
            if secret_like(key):
                v.append(f"FAIL config-secret {rel}: key '{key}' names a secret - this file is "
                         f"committed; put the value in .env and have the entry read it")
        for n in uncommented_groups(lines, lambda ln: bool(KEY_LINE.match(ln))):
            v.append(f"FAIL config-comment {rel}:{n}: no comment line directly above this group "
                     f"of keys - say what each value is for")
    return len(files)


def env_names_read(tree: ast.AST) -> set[str]:
    def is_environ(node: ast.AST) -> bool:
        return (isinstance(node, ast.Attribute) and node.attr == "environ"
                and isinstance(node.value, ast.Name) and node.value.id == "os")

    def reader_arg(node: ast.AST) -> ast.AST | None:
        if isinstance(node, ast.Call) and node.args:
            f = node.func
            if isinstance(f, ast.Attribute) and f.attr == "get" and is_environ(f.value):
                return node.args[0]
            if isinstance(f, ast.Attribute) and f.attr == "getenv" \
                    and isinstance(f.value, ast.Name) and f.value.id == "os":
                return node.args[0]
        if isinstance(node, ast.Subscript) and is_environ(node.value):
            return node.slice
        if isinstance(node, ast.Compare) and len(node.ops) == 1 \
                and isinstance(node.ops[0], ast.In) and is_environ(node.comparators[0]):
            return node.left
        return None

    names: set[str] = set()
    helpers: set[str] = set()
    for node in ast.walk(tree):
        arg = reader_arg(node)
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            names.add(arg.value)
        if isinstance(node, ast.Dict) and node.keys and all(
                isinstance(k, ast.Constant) and isinstance(k.value, str) and ENV_NAME.match(k.value)
                for k in node.keys):
            names |= {k.value for k in node.keys}
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            params = {a.arg for a in node.args.args}
            for sub in ast.walk(node):
                a = reader_arg(sub)
                if isinstance(a, ast.Name) and a.id in params:
                    helpers.add(node.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in helpers and node.args \
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            names.add(node.args[0].value)
    return names


def check_env_example(repo: Path, walking_fixture: bool, v: list[str]) -> None:
    read: dict[str, str] = {}
    entries = repo / "modules" / "_entries"
    for py in sorted(entries.glob("e_*.py")) if entries.is_dir() else []:
        rel = py.relative_to(repo).as_posix()
        if not walking_fixture and "assets/fixtures" in rel:
            continue
        text = py.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue  # check_env_reads and verify_modules report the parse error
        for name in env_names_read(tree):
            read.setdefault(name, rel)
    example = repo / ".env.example"
    if not example.is_file():
        for name, rel in sorted(read.items()):
            v.append(f"FAIL env-missing .env.example: {rel} reads {name}, and there is no "
                     f".env.example to say where its value comes from")
        return
    lines = example.read_text(encoding="utf-8").splitlines()
    present: set[str] = set()
    for n, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            m = ENV_COMMENTED.match(line)
            if m:
                present.add(m.group(1))
            continue
        m = ENV_LINE.match(line)
        if not m:
            v.append(f"FAIL env-line .env.example:{n}: not a comment and not NAME=value")
            continue
        name, value = m.group(1), m.group(2).strip().strip("\"'")
        present.add(name)
        if secret_like(name) and value and "replace-me" not in value \
                and not (value.startswith("<") and value.endswith(">")):
            v.append(f"FAIL env-secret .env.example:{n}: {name} has a value that could be real - "
                     f"leave it empty or write a placeholder such as <your key>")
    for n in uncommented_groups(lines, lambda ln: bool(ENV_LINE.match(ln.strip()))):
        v.append(f"FAIL env-comment .env.example:{n}: no comment line directly above this group "
                 f"of names - say where each value comes from")
    for name, rel in sorted(read.items()):
        if name not in present:
            v.append(f"FAIL env-missing .env.example: {rel} reads {name} - add it as {name}=, or "
                     f"commented out as '# {name}=<example>' when it is an optional override")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    walking_fixture = "assets/fixtures" in repo.as_posix()
    v: list[str] = []
    count = check_instance_config(repo, v)
    check_env_example(repo, walking_fixture, v)
    for line in v:
        print(line)
    print(f"check_config: {count} file(s) under project/config/, {len(v)} violation(s)")
    return 1 if v else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
