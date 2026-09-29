#!/usr/bin/env python3
"""verify_modules.py - the gate of the module-shape pattern skill, for the module tree.

One job: is the module tree legal. The registry generator is a separate skill
(generate-registry) and consumes --emit-facts from here, so "what counts as a
module" has exactly one implementation rather than two that can disagree.

Checks:
- naming: directories under modules/ that are modules carry the m_ prefix.
  Pre-m_ legacy dirs WARN (not fail) - see the adoption blueprint's rejoin step.
- internal/: never chartered, never counted as a module.
- skill-module imports: scripts under the skills tree never import modules' code, and
  code under modules/ never imports skills (framework files and runtime packs
  never import each other - root charter, Operating discipline).
- import graph (module laws 1 to 3): a module imports its own subtree or its
  ancestor chain and nothing else, and never code that sits in no m_
  directory; a file marked '# adhd:composition-root' may name concrete
  modules, and nothing may import such a file. Only a module itself imports
  from its own internal/ - not its children, not its parent, not an assembler.
- loose files (module law 6): no file sits directly under modules/, since a
  folder that groups modules holds no code.
- project/: its top level holds only config/, share/, state/ and playground/,
  and each folder under state/ and playground/ mirrors a module that exists.
  A stray playground folder fails; a stray state folder warns, since it is
  runtime data on this machine and deleting it is the user's decision.
- repository root: when a root AGENTS.md exists, every name at the top of the
  repo is a framework name, gitignored, or declared in Part II "Root names".
  The check compares names and does not open the files. Fixture trees with no
  charter are skipped, so pointing the gate at a planted import violation
  still tests that violation alone.
- fixture trees under assets/fixtures are skipped: they contain deliberate
  violations, and the gate is pointed at them explicitly to prove it fires.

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
    ".githooks", ".github", ".agents", "modules", "blueprints", "project",
})
# Used only when this tree is not a git repo, so a local environment still
# does not have to be declared. Inside a repo, gitignore is the authority.
UNTRACKED_NOISE = frozenset({".git", ".venv", "__pycache__", ".env"})
KIND_WORDS = frozenset({"entry", "tool"})
PROJECT_AREAS = frozenset({"config", "share", "state", "playground"})


def code_lines(path: Path):
    for n, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.split("#", 1)[0]
        if line.strip():
            yield n, line


def module_chain(parts: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """The module identity of a path: its m_ segments, in order. Everything else
    (internal/, file names, plain package dirs) is inside some module, not a
    module itself, so it does not change who you are."""
    chain: list[str] = []
    for p in parts:
        if p.startswith("m_"):
            chain.append(p)
        elif p == "internal":
            break
    return tuple(chain)


def is_composition_root(text: str) -> bool:
    """An assembler declares itself. It may name concrete modules; in exchange
    nothing may import it, so the marker has to be machine-visible."""
    return bool(re.search(r"^#\s*adhd:composition-root\b", text, re.M))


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


def lint_import_graph(repo: Path) -> list[str]:
    """Module laws 1 to 3: a module may import its own subtree and its ancestor
    chain, and nothing else. A sibling or a stranger is reachable only as an
    injected runtime handle, never an import."""
    v: list[str] = []
    mods = repo / "modules"
    if not mods.is_dir():
        return v
    # Relative to the root being linted: pointing the gate AT a fixture tree
    # must lint it, while walking the real repo must skip it.
    files = [p for p in sorted(mods.rglob("*.py"))
             if "assets/fixtures" not in p.relative_to(repo).as_posix()]
    roots = {}
    for py in files:
        try:
            text = py.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        roots[tuple(py.relative_to(repo).with_suffix("").parts)] = is_composition_root(text)
    for py in files:
        rel = py.relative_to(repo)
        text = py.read_text(encoding="utf-8", errors="replace")
        pkg = tuple(rel.with_suffix("").parts)
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            v.append(f"FAIL syntax {rel}: cannot parse ({e.msg} line {e.lineno})")
            continue
        mine = module_chain(pkg)
        exempt = is_composition_root(text)
        for lineno, target, names in import_targets(tree, pkg):
            if not target or target[0] != "modules":
                continue
            # A from-import name may be a submodule, so each one is judged as a
            # path of its own; an attribute name leaves the module chain unchanged.
            for full in [target + (n,) for n in names] or [target]:
                shown = f"{full[-1]} from {'.'.join(target)}" if names else ".".join(target)
                if roots.get(target) or roots.get(full):
                    v.append(f"FAIL import-root {rel}:{lineno}: imports the assembler "
                             f"{shown} - nothing may import a composition root, or its "
                             f"concrete knowledge spreads")
                    break
                theirs = module_chain(full)
                if "internal" in full and theirs != mine:
                    v.append(f"FAIL import-internal {rel}:{lineno}: imports {shown}, inside the "
                             f"internal/ of {'/'.join(theirs)} - internal/ is private to its own "
                             f"module, children and parent included; import from that module's "
                             f"files outside internal/")
                    continue
                if exempt:
                    continue
                if not theirs:
                    if mine:
                        v.append(f"FAIL import-loose {rel}:{lineno}: imports {shown}, which "
                                 f"belongs to no module - code outside every m_ directory is "
                                 f"reachable by all modules, which couples them all to it")
                    continue
                if theirs[:len(mine)] == mine:
                    continue  # own subtree
                if mine[:len(theirs)] == theirs:
                    continue  # ancestor chain: contracts flow down
                v.append(f"FAIL import-graph {rel}:{lineno}: imports {shown}, which is "
                         f"neither its own subtree nor an ancestor - a module knows no sibling "
                         f"exists, and knowledge of another module is a runtime handle, never "
                         f"an import")
    return v


def lint_loose_files(repo: Path) -> list[str]:
    """modules/ is the top grouping folder, and law 6 says a grouping folder
    holds no code: every file belongs inside some m_ directory."""
    mods = repo / "modules"
    if not mods.is_dir():
        return []
    return [f"FAIL loose-file {p.relative_to(repo)}: a file directly under modules/ belongs to no "
            f"module - a folder that groups modules holds no code (module law 6); move it into "
            f"the m_ directory that owns it"
            for p in sorted(mods.iterdir()) if p.is_file() and not p.name.startswith(".")]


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


def module_rows(repo: Path, warn: bool = False) -> tuple[list[tuple[str, bool, str]], list[str]]:
    rows, violations = [], []
    mods = repo / "modules"
    if not mods.is_dir():
        return rows, violations
    for d in sorted(p for p in mods.iterdir() if p.is_dir()):
        if d.name.startswith("."):
            continue
        if d.name.startswith("m_"):
            rows.append((f"modules/{d.name}", (d / "AGENTS.md").is_file(), ""))
        else:
            rows.append((f"modules/{d.name}", (d / "AGENTS.md").is_file(),
                         "pre-m_ legacy dir (tolerated until it is rebuilt)"))
            if warn:
                print(f"WARN naming modules/{d.name}: module directories carry the m_ prefix "
                      f"(legacy tolerated until the rejoin step)")
    for sub in sorted(mods.rglob("m_*")):
        if sub.parent == mods or not sub.is_dir():
            continue
        if any(part == "internal" for part in sub.relative_to(mods).parts):
            continue
        rows.append((str(sub.relative_to(repo)), (sub / "AGENTS.md").is_file(), "nested"))
    for ch in mods.rglob("AGENTS.md"):
        if "internal" in ch.relative_to(mods).parts:
            violations.append(f"FAIL internal {ch.relative_to(repo)}: internal/ is never chartered")
    return rows, violations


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


def _mirror(repo: Path, area: str, rel: tuple[str, ...], out: list[tuple[str, str]]) -> None:
    """Folders named for modules under project/<area>/ must name modules that
    exist. The first level always names a module; below it only m_ folders do,
    and everything else is the module's own content."""
    here = repo / "project" / area / Path(*rel) if rel else repo / "project" / area
    for child in sorted(here.iterdir(), key=lambda p: p.name):
        if child.name.startswith("."):
            continue
        shown = child.relative_to(repo).as_posix()
        if not rel and child.is_file():
            out.append((shown, "a file directly under project/" + area + "/ belongs to no module; "
                        "put it in the folder of the module it serves"))
            continue
        if not child.is_dir() or (rel and not child.name.startswith("m_")):
            continue
        chain = rel + (child.name,)
        if (repo / "modules" / Path(*chain)).is_dir():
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


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    mode = argv[2] if len(argv) > 2 else ""
    if mode == "--emit-facts":
        rows, _ = module_rows(repo)
        print(json.dumps({"modules": [{"path": p, "charter": c, "note": n} for p, c, n in rows]}))
        return 0
    violations = (lint_two_worlds(repo) + lint_import_graph(repo) + lint_loose_files(repo)
                  + lint_root(repo) + lint_project(repo))
    _, mod_v = module_rows(repo, warn=True)
    violations += mod_v
    for line in violations:
        print(line)
    print(f"verify_modules: {'CLEAN' if not violations else f'{len(violations)} violation(s)'}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
