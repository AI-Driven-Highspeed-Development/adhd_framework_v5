#!/usr/bin/env python3
"""verify_modules.py - the gate of the module-shape pattern skill, for the module tree.

One job: is the module tree legal. The registry generator is a separate skill
(generate-registry) and consumes --emit-facts from here, so "what counts as a
module", its kind, and who imports whom have exactly one implementation.

Checks:
- kinds and places (module law 7): the top of modules/ holds operations (m_),
  bindings (b_) and the three groupings _contracts/, _entries/, _libraries/;
  each grouping holds only its own kind (c_ dirs, e_*.py files, l_ dirs); an
  operation holds child operations and extensions (x_); nothing else holds a
  module. Anything else at those levels fails as kind-place.
- internal/: never chartered, never counted as a module, and only the module
  owning it imports from it.
- skill-module imports: scripts under the skills tree never import modules'
  code, and code under modules/ never imports skills (framework files and
  runtime packs never import each other - root charter, Operating discipline).
- import graph (module laws 8 to 12): what each kind may import; nothing
  imports an entry; no cycle among libraries, contracts or bindings; a
  contract imports only contracts and the standard library and defines no
  top-level function; only an entry imports dynamically.
- loose files (module law 6): no file sits directly under modules/ or a
  grouping folder outside its kind.
- project/: its top level holds only config/, share/, state/ and playground/,
  and each module-named folder under state/ and playground/ mirrors a module
  that exists. A stray playground folder fails; a stray state folder warns,
  since it is runtime data on this machine and deleting it is the user's
  decision.
- repository root: when a root AGENTS.md exists, every name at the top of the
  repo is a framework name, gitignored, or declared in Part II "Root names".
  The check compares names and does not open the files. Fixture trees with no
  charter are skipped, so pointing the gate at a planted import violation
  still tests that violation alone.
- fixture trees under assets/fixtures are skipped: they contain deliberate
  violations, and the gate is pointed at them explicitly to prove it fires.

Warnings the owner calls 應當 ("ought to") never fail: should-flatten, a
binding importing another binding; should-become-parent, a binding importing
operations nothing else imports. A binding's charter silences one by naming
its code under "## Kept warnings" with the reason.

Contracts shared with all gates: stdlib only; exit 0 = clean; every
violation prints as 'FAIL <subject>: <reason>'.

Usage:
  python3 verify_modules.py <repo-root>                # lint the module tree
  python3 verify_modules.py <repo-root> --emit-facts   # module facts as JSON, for the registry
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

# The skills tree root, relative to the repo. The vendor-neutral discovery
# convention every compliant harness is told to scan.
SKILLS_ROOT = ".agents/skills"

IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)")
SEPARATION_QUOTE = "framework files and runtime packs never import each other"
ROOT_HEADING = "### Root names"
# Names the constitution draws at the root, plus the two files every repo
# carries that the picture also names: the human README and gitignore.
FRAMEWORK_ROOT = frozenset({
    "AGENTS.md", "REGISTRY.md", "README.md", ".gitignore",
    ".githooks", ".github", ".agents", "modules", "blueprints", "project", "adhd.lock",
})
# Used only when this tree is not a git repo, so a local environment still
# does not have to be declared. Inside a repo, gitignore is the authority.
UNTRACKED_NOISE = frozenset({".git", ".venv", "__pycache__", ".env"})
KIND_WORDS = frozenset({"entry", "tool"})
PROJECT_AREAS = frozenset({"config", "share", "state", "playground"})

# Module law 7: a directory's prefix names its kind.
DIR_KINDS = {"m_": "operation", "x_": "extension", "b_": "binding",
             "l_": "library", "c_": "contract"}
# The three groupings at the top of modules/, and the prefix each holds.
GROUPS = {"_libraries": "l_", "_contracts": "c_", "_entries": "e_"}
TOP_KINDS = frozenset({"operation", "binding"})
# What a module of each kind may hold as a child module directory.
HOLDS = {"operation": frozenset({"operation", "extension"})}
# Module laws 8 to 11: the kinds each kind may import, besides its own files.
MAY_IMPORT = {
    "operation": frozenset({"library", "contract"}),  # plus its own subtree's operations
    "extension": frozenset({"library", "contract"}),  # plus its direct parent
    "binding": frozenset({"operation", "extension", "binding", "library", "contract"}),
    "library": frozenset({"library"}),
    "contract": frozenset({"contract"}),
    "entry": frozenset({"operation", "extension", "binding", "library", "contract"}),
}
ACYCLIC = frozenset({"library", "contract", "binding"})
SKIP = frozenset({"__pycache__", "internal"})
KEPT_HEADING = "## Kept warnings"


def code_lines(path: Path):
    for n, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.split("#", 1)[0]
        if line.strip():
            yield n, line


def dir_kind(name: str) -> str | None:
    return DIR_KINDS.get(name[:2]) if len(name) > 2 else None


class Tree:
    """The module tree under one repo root: which directory is a module, of
    which kind, and which module holds a given path."""

    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.mods = repo / "modules"

    def is_module_dir(self, parts: tuple[str, ...]) -> bool:
        return bool(parts) and dir_kind(parts[-1]) is not None and (self.mods / Path(*parts)).is_dir()

    def owner(self, parts: tuple[str, ...]) -> tuple[tuple[str, ...], str] | None:
        """The module holding a path given relative to modules/, as (module
        parts, kind), or None when the path lies in no module."""
        if not parts:
            return None
        if parts[0] == "_entries":
            if len(parts) >= 2 and parts[1].startswith("e_") and \
                    (self.mods / "_entries" / f"{parts[1]}.py").is_file():
                return ("_entries", parts[1]), "entry"
            return None
        found = None
        for i, part in enumerate(parts):
            if part == "internal":
                break
            if self.is_module_dir(parts[:i + 1]):
                found = (parts[:i + 1], dir_kind(part))
        return found


def show(parts: tuple[str, ...], kind: str) -> str:
    return "modules/" + "/".join(parts) + (".py" if kind == "entry" else "")


def import_targets(tree: ast.AST, pkg: tuple[str, ...]) -> list[tuple[int, tuple[str, ...], tuple[str, ...]]]:
    """Every import in the file, resolved to an absolute dotted path, plus the
    names a from-import pulls out of it. Relative imports are resolved against
    the file's own package so that '..m_sibling' is seen for what it is, and the
    names are kept because 'from modules import m_sibling' names the module in
    the second half."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out.append((node.lineno, tuple(a.name.split(".")), ()))
        elif isinstance(node, ast.ImportFrom):
            mod = tuple(node.module.split(".")) if node.module else ()
            names = tuple(a.name for a in node.names if a.name != "*")
            if node.level:
                base = pkg[:len(pkg) - node.level] if node.level <= len(pkg) else ()
                out.append((node.lineno, base + mod, names))
            else:
                out.append((node.lineno, mod, names))
    return out


def dynamic_imports(tree: ast.AST) -> list[tuple[int, str]]:
    """importlib, __import__ and sys.modules: ways to reach code the import
    graph cannot see."""
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            hits += [(node.lineno, "import importlib") for a in node.names
                     if a.name.split(".")[0] == "importlib"]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "importlib":
            hits.append((node.lineno, "from importlib import ..."))
        elif isinstance(node, ast.Name) and node.id == "__import__":
            hits.append((node.lineno, "__import__"))
        elif isinstance(node, ast.Attribute) and node.attr == "modules" \
                and isinstance(node.value, ast.Name) and node.value.id == "sys":
            hits.append((node.lineno, "sys.modules"))
    return sorted(set(hits))


def python_files(repo: Path) -> list[Path]:
    mods = repo / "modules"
    if not mods.is_dir():
        return []
    # Relative to the root being linted: pointing the gate AT a fixture tree
    # must lint it, while walking the real repo must skip it.
    return [p for p in sorted(mods.rglob("*.py"))
            if "assets/fixtures" not in p.relative_to(repo).as_posix()]


class Graph:
    """The import graph between modules, with every violation found while
    building it."""

    def __init__(self, repo: Path) -> None:
        self.tree = Tree(repo)
        self.violations: list[str] = []
        self.edges: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
        self.kinds: dict[tuple[str, ...], str] = {}
        for py in python_files(repo):
            self._file(repo, py)
        self._cycles()

    def _file(self, repo: Path, py: Path) -> None:
        rel = py.relative_to(repo)
        text = py.read_text(encoding="utf-8", errors="replace")
        pkg = tuple(rel.with_suffix("").parts)
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            self.violations.append(f"FAIL syntax {rel}: cannot parse ({e.msg} line {e.lineno})")
            return
        mine = self.tree.owner(pkg[1:])
        if mine is None:
            return  # loose code: lint_tree reports the file itself
        me, my_kind = mine
        self.kinds[me] = my_kind
        self.edges.setdefault(me, set())
        if my_kind != "entry":
            for lineno, what in dynamic_imports(tree):
                self.violations.append(
                    f"FAIL dynamic-import {rel}:{lineno}: {what} outside an entry - an import the "
                    f"graph cannot see escapes every rule below; only an entry may load code by name")
        if my_kind == "contract":
            self._contract_body(rel, tree)
        for lineno, target, names in import_targets(tree, pkg):
            if not target:
                continue
            if target[0] != "modules":
                if my_kind == "contract" and target[0] not in sys.stdlib_module_names \
                        and target[0] != "__future__":
                    self.violations.append(
                        f"FAIL contract-import {rel}:{lineno}: imports {'.'.join(target)}, which is "
                        f"not the standard library - a contract imports only contracts and the "
                        f"standard library, so every side can import it")
                continue
            # A from-import name may be a submodule, so each one is judged as a
            # path of its own; an attribute name leaves the owner unchanged.
            for full in [target + (n,) for n in names] or [target]:
                shown = f"{full[-1]} from {'.'.join(target)}" if names else ".".join(target)
                if self._judge(rel, lineno, me, my_kind, full, shown):
                    break

    def _contract_body(self, rel: Path, tree: ast.Module) -> None:
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.violations.append(
                    f"FAIL contract-content {rel}:{node.lineno}: defines function {node.name} - a "
                    f"contract holds only value types, exceptions and Protocols; logic belongs in "
                    f"a library or in the module that implements the contract")

    def _judge(self, rel: Path, lineno: int, me: tuple[str, ...], my_kind: str,
               full: tuple[str, ...], shown: str) -> bool:
        """Record one import; True when the from-import's other names need no judging."""
        theirs = self.tree.owner(full[1:])
        where = f"{rel}:{lineno}"
        if "internal" in full:
            holder = full[1:full.index("internal")]
            if holder != me:
                self.violations.append(
                    f"FAIL import-internal {where}: imports {shown}, inside the internal/ of "
                    f"modules/{'/'.join(holder)} - internal/ is private to its own module, children "
                    f"and parent included; import from that module's files outside internal/")
                return False
        if theirs is None:
            if full[1:] and full[1] in GROUPS and len(full) == 2:
                return False  # the grouping package itself; its names are judged one by one
            self.violations.append(
                f"FAIL import-loose {where}: imports {shown}, which belongs to no module - code "
                f"outside every module directory is reachable by all modules, which couples them "
                f"all to it")
            return True
        them, their_kind = theirs
        if them == me:
            return False
        self.edges[me].add(them)
        self.kinds[them] = their_kind
        if their_kind == "entry":
            self.violations.append(
                f"FAIL import-entry {where}: imports {shown}, an entry - nothing imports an entry "
                f"(module law 12), so the settings and secrets it reads end where they are read")
            return True
        if self._allowed(me, my_kind, them, their_kind):
            return False
        if my_kind == "operation" and me[:len(them)] == them:
            reason = (f"{show(them, their_kind)} is its own ancestor - a child knows nothing above "
                      f"it (module law 8); take what it needs as a constructor argument typed by "
                      f"a contract")
            code = "import-parent"
        elif my_kind == "operation" and their_kind == "extension":
            reason = (f"{show(them, their_kind)} is an extension - no operation imports an "
                      f"extension (module law 9); the binding or entry that builds this operation "
                      f"hands the extension's hooks in")
            code = "import-extension"
        else:
            reason = (f"{article(my_kind)} {my_kind} may not import {article(their_kind)} {their_kind} there - see module laws 8 to 11 "
                      f"for what each kind may import")
            code = "import-graph"
        self.violations.append(f"FAIL {code} {where}: imports {shown}; {reason}")
        return True

    @staticmethod
    def _allowed(me: tuple[str, ...], my_kind: str, them: tuple[str, ...], their_kind: str) -> bool:
        if their_kind in MAY_IMPORT[my_kind]:
            return True
        if my_kind == "operation" and their_kind == "operation":
            return them[:len(me)] == me  # its own subtree
        if my_kind == "extension":
            return them == me[:-1]  # its direct parent
        return False

    def _cycles(self) -> None:
        seen: set[tuple[tuple[str, ...], ...]] = set()
        for start, kind in sorted(self.kinds.items()):
            if kind not in ACYCLIC:
                continue
            stack = [(start, (start,))]
            while stack:
                node, path = stack.pop()
                for nxt in sorted(self.edges.get(node, ())):
                    if self.kinds.get(nxt) != kind:
                        continue
                    if nxt == start:
                        ring = path[path.index(min(path)):] + path[:path.index(min(path))]
                        if ring not in seen:
                            seen.add(ring)
                            loop = " -> ".join(show(p, kind) for p in ring + (ring[0],))
                            self.violations.append(
                                f"FAIL import-cycle {show(start, kind)}: {loop} - {kind} imports "
                                f"never form a cycle, or neither side can change without the other")
                    elif nxt not in path:
                        stack.append((nxt, path + (nxt,)))

    def warnings(self) -> list[dict]:
        """The 應當 warnings: structure that ought to change, never a failure."""
        out = []
        importers: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
        for src, dsts in self.edges.items():
            for dst in dsts:
                importers.setdefault(dst, set()).add(src)
        for b, kind in sorted(self.kinds.items()):
            if kind != "binding":
                continue
            kept = kept_warnings(self.tree.mods / Path(*b) / "AGENTS.md")
            for other in sorted(d for d in self.edges.get(b, ()) if self.kinds.get(d) == "binding"):
                out.append({"code": "should-flatten", "module": show(b, kind), "kept": "should-flatten" in kept,
                            "detail": f"imports the binding {show(other, 'binding')}; move what it uses "
                                      f"into this binding, or both into the operation they serve"})
            ops = sorted(d for d in self.edges.get(b, ()) if self.kinds.get(d) == "operation")
            if ops and all(importers.get(op, set()) == {b} for op in ops):
                names = ", ".join(show(op, "operation") for op in ops)
                out.append({"code": "should-become-parent", "module": show(b, kind),
                            "kept": "should-become-parent" in kept,
                            "detail": f"is the only importer of {names}; as an operation holding them "
                                      f"as children it would keep them out of every other binding's reach"})
        return out


def article(kind: str) -> str:
    return "an" if kind[0] in "aeiou" else "a"


def kept_warnings(charter: Path) -> set[str]:
    """Warning codes a binding's charter lists under its Kept warnings heading."""
    if not charter.is_file():
        return set()
    text = charter.read_text(encoding="utf-8", errors="replace")
    if KEPT_HEADING not in text:
        return set()
    body = text.split(KEPT_HEADING, 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"`(should-[a-z-]+)`", body))


def lint_tree(repo: Path) -> tuple[list[tuple[str, str, bool, str]], list[str]]:
    """Every module with its kind (module law 7), and every directory or file
    sitting where no kind may sit."""
    mods = repo / "modules"
    rows: list[tuple[str, str, bool, str]] = []
    v: list[str] = []
    if not mods.is_dir():
        return rows, v
    groups = ", ".join(sorted(GROUPS))
    for child in sorted(mods.iterdir(), key=lambda p: p.name):
        if child.name.startswith(".") or child.name == "__pycache__":
            continue
        rel = child.relative_to(repo).as_posix()
        if child.is_file():
            v.append(f"FAIL loose-file {rel}: a file directly under modules/ belongs to no module - "
                     f"a folder that groups modules holds no code (module law 6); move it into the "
                     f"module that owns it, or into modules/_entries/ if it starts a process")
        elif child.name in GROUPS:
            _lint_group(repo, child, rows, v)
        elif dir_kind(child.name) in TOP_KINDS:
            rows.append((rel, dir_kind(child.name), (child / "AGENTS.md").is_file(), ""))
            _lint_inside(repo, child, dir_kind(child.name), rows, v)
        else:
            v.append(f"FAIL kind-place {rel}: the top of modules/ holds only operations (m_), "
                     f"bindings (b_) and the groupings {groups} (module law 7)")
    for ch in mods.rglob("AGENTS.md"):
        if "internal" in ch.relative_to(mods).parts:
            v.append(f"FAIL internal {ch.relative_to(repo)}: internal/ is never chartered")
    return rows, v


def _lint_group(repo: Path, group: Path, rows: list, v: list[str]) -> None:
    prefix = GROUPS[group.name]
    kind = {"l_": "library", "c_": "contract", "e_": "entry"}[prefix]
    for item in sorted(group.iterdir(), key=lambda p: p.name):
        if item.name.startswith(".") or item.name == "__pycache__":
            continue
        rel = item.relative_to(repo).as_posix()
        if kind == "entry":
            if item.is_file() and item.name.startswith("e_") and item.suffix == ".py":
                rows.append((rel, kind, False, ""))
            else:
                v.append(f"FAIL kind-place {rel}: modules/_entries/ holds only entry files named "
                         f"e_<name>.py (module law 7); code an entry calls belongs in a module")
            continue
        if item.is_dir() and item.name.startswith(prefix):
            rows.append((rel, kind, (item / "AGENTS.md").is_file(), ""))
            _lint_inside(repo, item, kind, rows, v)
        else:
            v.append(f"FAIL kind-place {rel}: modules/{group.name}/ holds only {kind} directories "
                     f"named {prefix}<name> (module law 7)")


def _lint_inside(repo: Path, folder: Path, kind: str, rows: list, v: list[str],
                 plain: bool = False) -> None:
    """Walk one module's own folder. A module directory found here must be a
    kind this module may hold, sitting directly in it."""
    for sub in sorted(folder.iterdir(), key=lambda p: p.name):
        if not sub.is_dir() or sub.name.startswith(".") or sub.name in SKIP:
            continue
        sub_kind = dir_kind(sub.name)
        rel = sub.relative_to(repo).as_posix()
        if sub_kind is None:
            _lint_inside(repo, sub, kind, rows, v, plain=True)
            continue
        if plain or sub_kind not in HOLDS.get(kind, ()):
            held = HOLDS.get(kind)
            what = ("child operations and extensions, directly in its own folder" if held
                    else "no module directory")
            v.append(f"FAIL kind-place {rel}: {article(sub_kind)} {sub_kind} cannot sit here - {article(kind)} {kind} holds {what} "
                     f"(module law 7)")
            continue
        parent = folder.relative_to(repo).as_posix()
        rows.append((rel, sub_kind, (sub / "AGENTS.md").is_file(), f"inside {parent}"))
        _lint_inside(repo, sub, sub_kind, rows, v)


def module_import_names(repo: Path) -> set[str]:
    """Every name that importing would reach module code: 'modules' itself plus
    each top-level directory under it, since a module may be on sys.path
    directly. Derived, never a hardcoded product name."""
    names = {"modules"}
    mods = repo / "modules"
    if mods.is_dir():
        names |= {d.name for d in mods.iterdir() if d.is_dir() and not d.name.startswith(".")}
    return names


def lint_two_worlds(repo: Path) -> list[str]:
    v = []
    skill_py = [p for p in sorted((repo / SKILLS_ROOT).rglob("*.py"))
                if "assets/fixtures" not in p.relative_to(repo).as_posix()] \
        if (repo / SKILLS_ROOT).is_dir() else []
    for py in skill_py:
        for n, line in code_lines(py):
            m = IMPORT_RE.match(line)
            if m and (m.group(1).split(".")[0] in module_import_names(repo)):
                v.append(f"FAIL skill-module-import {py.relative_to(repo)}:{n}: skills import module code ({m.group(1)}) - {SEPARATION_QUOTE}")
    for py in sorted((repo / "modules").rglob("*.py")) if (repo / "modules").is_dir() else []:
        for n, line in code_lines(py):
            m = IMPORT_RE.match(line)
            if m and m.group(1).startswith("skills"):
                v.append(f"FAIL skill-module-import {py.relative_to(repo)}:{n}: module code imports skills ({m.group(1)}) - {SEPARATION_QUOTE}")
    return v


def _git_ignores(repo: Path, name: str) -> bool:
    """True when the name is noise the layout does not judge."""
    if name == ".git":
        return True
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "check-ignore", "-q", "--", name],
            capture_output=True,
        )
    except OSError:
        result = None
    if result is not None and result.returncode == 0:
        return True
    if result is None or result.returncode != 1:
        return name in UNTRACKED_NOISE
    return False


def _root_section(text: str) -> str | None:
    """The body of Part II's Root names section, or None when the heading is absent."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == ROOT_HEADING:
            start = i + 1
            break
    if start is None:
        return None
    end = len(lines)
    for i in range(start, len(lines)):
        if lines[i].startswith("### ") or lines[i].startswith("## "):
            end = i
            break
    return "\n".join(lines[start:end])


def _root_rows(body: str) -> list[tuple[str, str]] | str:
    """Parsed (path, kind) rows, or a short reason the section cannot be read."""
    stripped = body.strip()
    if not stripped:
        return "empty"
    if stripped == "none":
        return []
    rows: list[tuple[str, str]] = []
    for line in body.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        path, kind = cells[0].strip("`").strip(), cells[1].strip("`").strip()
        if path in ("Path", "") or set(path) <= set("-: "):
            continue
        rows.append((path, kind))
    if not rows:
        return "unreadable"
    return rows


def lint_root(repo: Path) -> list[str]:
    """The repository root is a closed set. Names only: the file is not opened."""
    charter = repo / "AGENTS.md"
    if not charter.is_file():
        return []
    body = _root_section(charter.read_text(encoding="utf-8", errors="replace"))
    if body is None:
        return ["FAIL root: Part II has no Root names section"]
    parsed = _root_rows(body)
    if parsed == "empty":
        return ["FAIL root: Root names section is empty; write none or a table"]
    if parsed == "unreadable":
        return ["FAIL root: Root names must be the word none or a table"]
    violations: list[str] = []
    declared: dict[str, str] = {}
    for path, kind in parsed:
        if "/" in path or path in (".", "..") or not path:
            violations.append(f"FAIL root {path}: a root name is one path segment")
            continue
        if kind not in KIND_WORDS:
            violations.append(f"FAIL root {path}: Root names kind must be entry or tool, not {kind!r}")
            continue
        if path in declared:
            violations.append(f"FAIL root {path}: declared more than once")
            continue
        if path in FRAMEWORK_ROOT:
            violations.append(f"FAIL root {path}: a framework name is already allowed and is not declared")
            continue
        declared[path] = kind
        target = repo / path
        if target.is_dir():
            violations.append(f"FAIL root {path}: a Root names row must name a file")
    for child in sorted(repo.iterdir(), key=lambda p: p.name):
        if _git_ignores(repo, child.name):
            continue
        if child.name in FRAMEWORK_ROOT or child.name in declared:
            continue
        violations.append(
            f"FAIL root {child.name}: at the repository root, not a framework name, "
            f"and not declared in Part II Root names")
    return violations


def _names_module(name: str) -> bool:
    return dir_kind(name) is not None or name.startswith("e_") or name in GROUPS


def _module_exists(repo: Path, chain: tuple[str, ...]) -> bool:
    mods = repo / "modules"
    if chain[0] == "_entries" and len(chain) == 2:
        return (mods / "_entries" / f"{chain[1]}.py").is_file()
    return (mods / Path(*chain)).is_dir()


def _mirror(repo: Path, area: str, rel: tuple[str, ...], out: list[tuple[str, str]]) -> None:
    """Folders named for modules under project/<area>/ must name modules that
    exist. The first level always names a module or a grouping; below it only
    folders named like a module do, and everything else is the module's own
    content."""
    here = repo / "project" / area / Path(*rel) if rel else repo / "project" / area
    for child in sorted(here.iterdir(), key=lambda p: p.name):
        if child.name.startswith("."):
            continue
        shown = child.relative_to(repo).as_posix()
        if not rel and child.is_file():
            out.append((shown, "a file directly under project/" + area + "/ belongs to no module; "
                        "put it in the folder of the module it serves"))
            continue
        if not child.is_dir() or (rel and not _names_module(child.name)):
            continue
        chain = rel + (child.name,)
        if _module_exists(repo, chain):
            if not (chain[0] == "_entries" and len(chain) == 2):
                _mirror(repo, area, chain, out)
        else:
            out.append((shown, f"mirrors modules/{'/'.join(chain)}, which does not exist - the "
                        f"module was renamed or deleted, or the folder was misnamed"))


def lint_project(repo: Path) -> list[str]:
    """project/ is a closed set, and state/ and playground/ mirror module paths.
    A stray playground folder is tracked content and fails; a stray state folder
    is runtime data on this machine only, so it warns and is never touched."""
    proj = repo / "project"
    if not proj.is_dir():
        return []
    v: list[str] = []
    for child in sorted(proj.iterdir(), key=lambda p: p.name):
        if child.name.startswith("."):
            continue
        if child.name not in PROJECT_AREAS:
            v.append(f"FAIL project-layout project/{child.name}: the top of project/ holds only "
                     f"config/, share/, state/ and playground/; a new category needs a charter "
                     f"amendment")
    for area in ("playground", "state"):
        if not (proj / area).is_dir():
            continue
        found: list[tuple[str, str]] = []
        _mirror(repo, area, (), found)
        for shown, reason in found:
            if area == "state":
                print(f"WARN project-mirror {shown}: {reason}. It is runtime data, so this gate "
                      f"only reports it; deleting it is the user's decision")
            else:
                v.append(f"FAIL project-mirror {shown}: {reason}")
    return v


def facts(repo: Path) -> dict:
    rows, _ = lint_tree(repo)
    graph = Graph(repo)
    imports = {show(src, graph.kinds[src]): sorted(show(d, graph.kinds[d]) for d in dsts)
               for src, dsts in sorted(graph.edges.items()) if dsts}
    return {"modules": [{"path": p, "kind": k, "charter": c, "note": n} for p, k, c, n in rows],
            "imports": imports, "warnings": graph.warnings()}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    mode = argv[2] if len(argv) > 2 else ""
    if mode == "--emit-facts":
        print(json.dumps(facts(repo)))
        return 0
    _, tree_v = lint_tree(repo)
    graph = Graph(repo)
    for w in graph.warnings():
        if not w["kept"]:
            print(f"WARN {w['code']} {w['module']}: {w['detail']}")
    violations = lint_two_worlds(repo) + tree_v + graph.violations + lint_root(repo) + lint_project(repo)
    for line in violations:
        print(line)
    print(f"verify_modules: {'CLEAN' if not violations else f'{len(violations)} violation(s)'}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
