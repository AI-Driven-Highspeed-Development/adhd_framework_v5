"""Land a module from another repository into this one, pin one for review, or check that nothing landed was edited.

Import copies a published module subtree into this repository's `modules/` tree as ordinary source, and records the
copy in `adhd.lock`. The skills that bind the subtree - a pattern whose `applies-to` matches a file inside it - land
with it, so a project that takes part of a product takes that part's patterns and no others. The commit hook runs the
check, which fails as soon as a landed subtree differs from the hash in its entry.

A landing comes from a checkout of a repository the owner controls, at its current commit. An entry that names a
publisher key is refused: signature checking is not built, and a landed release from another publisher waits for it.

Usage:
  python3 land_module.py <repo-root> --check                      the check, which is what the commit hook runs
  python3 land_module.py <source-repo> pin <module-path>          print the hash and the bound skills of a subtree, to review before a landing

<module-path> is the subtree's path in the source tree: modules/<name>/..., or modules/_libraries/<l_name>.
  python3 land_module.py <target-repo> land --from <source-repo> <module-path> [--wire <module-path> ...] [--update]
                                                                   copy the subtree and its bound skills, write the entry, add the hook lines

Owning procedure skill: create-module. The shape of the entry and of the lockfile is module-exchange. FAIL labels:
  lock-content   a landed subtree does not hash to the hash in its entry - it was edited by hand, or a newer set was
                 copied over it without a landing; restore it, or land again with --update from the source
  lock-skill     a skill an entry lists is not in this repository - restore it, or remove it from the entry
  lock-skills    an entry lists a skill that binds nothing in its subtree, or a skill that binds the subtree is not listed
  lock-signed    an entry names a publisher key, and signature checking is not built
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath

LOCK = Path("adhd.lock")
LOCK_HEAD = "# adhd.lock - one pinned entry per imported module\n"
SKILLS = Path(".agents/skills")
HOOK = Path(".githooks/pre-commit")
MODULE_PREFIXES = ("m_", "x_", "b_", "l_", "c_")
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
MARKER_STAMP = re.compile(r"adhd:framework-charter v(\d+)")
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
APPLIES = re.compile(r"^[ \t]*applies-to:\s*\"?([^\"\n]+)\"?\s*$", re.M)
GATES = re.compile(r"^[ \t]*gates:\s*\"?([^\"\n]+)\"?\s*$", re.M)


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return done.stdout.strip()


def _tree_files(root: Path) -> list[Path]:
    if root.is_file():  # an entry is one file, and a file holds no tree
        return [root]
    return sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink()
                  and p.suffix != ".pyc" and not SKIP_DIRS.intersection(p.parts))


def tree_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in _tree_files(root):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def _is_module(path: Path) -> bool:
    """A module is a directory with its charter. An entry is the other thing that can be landed: one file,
    modules/_entries/e_<name>.py, which has no charter because it is one file."""
    if path.is_file():
        return path.parent.name == "_entries" and path.name.startswith("e_") and path.suffix == ".py"
    return path.is_dir() and path.name.startswith(MODULE_PREFIXES) and (path / "AGENTS.md").is_file()


def bound_skills(repo: Path, subtree: Path) -> list[str]:
    """Pattern skills of `repo` outside dev-pattern whose applies-to matches a file inside `subtree`, as paths relative to the repo."""
    rel_files = [p.relative_to(repo).as_posix() for p in _tree_files(subtree)]
    found: list[str] = []
    for skill in sorted((repo / SKILLS).glob("*-pattern/*/SKILL.md")):
        if skill.parent.parent.name == "dev-pattern":
            continue  # the framework's own patterns arrive with the framework set, never with a module
        text = skill.read_text(encoding="utf-8")
        front = FRONT.search(text)
        if not front:
            continue
        globs = [g.strip() for g in (APPLIES.search(front.group(1)).group(1) if APPLIES.search(front.group(1)) else "").split(",") if g.strip()]
        if any(PurePosixPath(rel).match(glob) for glob in globs for rel in rel_files):
            found.append(skill.parent.relative_to(repo).as_posix())
    return found


def _entries(text: str) -> list[tuple[str, dict]]:
    """Every [[import]] entry as (its raw text, its parsed table)."""
    out: list[tuple[str, dict]] = []
    for match in re.finditer(r"(?ms)^\[\[import\]\]\n.*?(?=^\[\[import\]\]\n|\Z)", text):
        try:
            table = tomllib.loads(match.group(0))["import"][0]
        except (tomllib.TOMLDecodeError, KeyError, IndexError):
            continue
        out.append((match.group(0), table))
    return out


def check(repo: Path) -> list[str]:
    findings: list[str] = []
    lock = repo / LOCK
    if not lock.is_file():
        return findings
    text = lock.read_text(encoding="utf-8")
    for raw, entry in _entries(text):
        where = f"{LOCK}:{entry.get('path', '?')}"
        path = entry.get("path")
        if entry.get("key"):
            findings.append(f"FAIL lock-signed {where}: the entry names a publisher key and signature checking is "
                            "not built - a landed release from another publisher waits for it")
        if not isinstance(path, str) or not (repo / path).exists():
            continue  # check_exchange names a path that is not in the tree
        held = tree_hash(repo / path)
        if entry.get("hash") != held:
            findings.append(f"FAIL lock-content {where}: the subtree on disk hashes to {held} and the entry says "
                            f"{entry.get('hash')} - it was edited by hand, or copied over without a landing; restore "
                            "it, or land it again with --update from the source")
        listed = entry.get("skills", [])
        bound = bound_skills(repo, repo / path)
        for skill in listed:
            if not (repo / skill / "SKILL.md").is_file():
                findings.append(f"FAIL lock-skill {where}: {skill} is not in this repository - restore it, or remove "
                                "it from the entry's skills")
        for skill in [s for s in listed if s not in bound and (repo / s / "SKILL.md").is_file()]:
            findings.append(f"FAIL lock-skills {where}: {skill} is listed and binds nothing in {path} - remove it "
                            "from the entry, or move the file it describes")
        for skill in [s for s in bound if s not in listed]:
            findings.append(f"FAIL lock-skills {where}: {skill} binds a file in {path} and is not listed - add it to "
                            "the entry's skills, so it travels with the module")
    return findings


def pin(source: Path, module: Path) -> list[str]:
    rel = module.relative_to(source).as_posix()
    lines = [f"hash  = \"{tree_hash(module)}\"", f"skills = {bound_skills(source, module)}",
             f"commit = {_git(source, 'rev-parse', 'HEAD')}", f"path   = {rel}"]
    dirty = _git(source, "status", "--porcelain", "--", rel)
    if dirty:
        lines.append("REFUSED: the subtree has uncommitted changes in the source - commit them before a landing")
    return lines


def _lock_text(text: str, rel: str, entry_lines: list[str]) -> str:
    for raw, table in _entries(text):
        if table.get("path") == rel:
            return text.replace(raw, "\n".join(entry_lines) + "\n\n", 1)
    head = "" if text.strip() else LOCK_HEAD
    return text.rstrip("\n") + ("\n\n" if text.strip() else "") + head + "\n".join(entry_lines) + "\n"


def _hook_lines(repo: Path, skills: list[str]) -> list[str]:
    """One hook line per gate a landed skill names, each absent from the hook today."""
    hook = repo / HOOK
    text = hook.read_text(encoding="utf-8") if hook.is_file() else ""
    lines: list[str] = []
    for skill in skills:
        front = FRONT.search((repo / skill / "SKILL.md").read_text(encoding="utf-8"))
        found = GATES.search(front.group(1)) if front else None
        for gate in [g.strip() for g in (found.group(1).split(",") if found else []) if g.strip() and g.strip() != "review"]:
            script = (repo / skill / "scripts" / f"{gate}.py").relative_to(repo).as_posix()
            line = f"python3 {script} . || fail=1"
            if line not in text:
                lines.append(line)
    return lines


def land(target: Path, source: Path, module: Path, wires: list[str], update: bool) -> tuple[list[str], int]:
    """Returns what to print and the exit code. Nothing is written unless every check passes."""
    rel = module.relative_to(source).as_posix()
    if not _is_module(module):
        return [f"REFUSED: {rel} in the source is neither a module directory with its own AGENTS.md nor an "
                "entry file under modules/_entries/"], 1
    if _git(source, "status", "--porcelain", "--", rel):
        return ["REFUSED: the subtree has uncommitted changes in the source - commit them before a landing"], 1
    dest = target / rel
    lock = target / LOCK
    text = lock.read_text(encoding="utf-8") if lock.is_file() else ""
    known = next((t for _, t in _entries(text) if t.get("path") == rel), None)
    if known and known.get("key"):
        return ["REFUSED: the entry names a publisher key and signature checking is not built"], 1
    if dest.exists():
        if not update:
            return [f"REFUSED: {rel} already exists here - land again with --update to replace it"], 1
        if not known or known.get("hash") != tree_hash(dest):
            return [f"REFUSED: {rel} is on disk with no matching entry, or was edited by hand after it landed - "
                    "restore it before an update"], 1
    skills = bound_skills(source, module)
    for skill in skills:
        here = target / skill
        if here.exists() and tree_hash(here) != tree_hash(source / skill):
            return [f"REFUSED: {skill} is already here with different content - two publishers ship that name; "
                    "rename one at its source"], 1
    for wire in wires:
        if not (target / wire).exists():
            return [f"REFUSED: wire {wire} is not in this repository - land what the module imports first"], 1
    stamp = MARKER_STAMP.search((target / "AGENTS.md").read_text(encoding="utf-8"))
    held = tree_hash(module)
    # everything passed: write
    if dest.exists():
        dest.unlink() if dest.is_file() else shutil.rmtree(dest)
    if module.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(module, dest)
    else:
        shutil.copytree(module, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    for skill in skills:
        if not (target / skill).exists():
            shutil.copytree(source / skill, target / skill, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    entry = ["[[import]]", f"from  = \"{source}@{_git(source, 'rev-parse', 'HEAD')}\"", f"path  = \"{rel}\"",
             f"stamp = \"v{stamp.group(1) if stamp else 'n'}\"", f"hash  = \"{held}\""]
    if wires:
        entry.append("wires = [" + ", ".join(f"\"{w}\"" for w in wires) + "]")
    if skills:
        entry.append("skills = [" + ", ".join(f"\"{s}\"" for s in skills) + "]")
    lock.write_text(_lock_text(text, rel, entry), encoding="utf-8")
    hook = target / HOOK
    added = _hook_lines(target, skills)
    if added:
        lines = hook.read_text(encoding="utf-8").split("\n")
        last = max(i for i, l in enumerate(lines) if l.rstrip().endswith("|| fail=1"))
        lines[last + 1:last + 1] = added
        hook.write_text("\n".join(lines), encoding="utf-8")
    out = [f"landed {rel} and {len(skills)} skill(s): {', '.join(skills) or 'none'}",
           f"wrote the entry in {LOCK}" + (f" and {len(added)} line(s) in {HOOK}" if added else ""),
           "next: regenerate REGISTRY.md and .gitignore, write the instance config the module's charter asks for, "
           "run the gate suite, and commit the landing on its own"]
    return out, 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--check":
        repo = Path(argv[0]).resolve()
        if not repo.is_dir():
            print(f"error: {argv[0]} does not exist"); return 2
        findings = check(repo)
        for line in findings:
            print(line)
        print(f"land_module: checked {LOCK}, {len(findings)} violation(s)")
        return 1 if findings else 0
    if len(argv) == 3 and argv[1] == "pin":
        source = Path(argv[0]).resolve()
        module = (source / argv[2]).resolve()
        if not _is_module(module):
            print(f"error: {argv[2]} is not a module directory in {source}"); return 2
        for line in pin(source, module):
            print(line)
        return 0
    if len(argv) >= 5 and argv[1] == "land" and argv[2] == "--from":
        source = Path(argv[3]).resolve()
        rest = argv[4:]
        wires: list[str] = []
        update = False
        positional: list[str] = []
        it = iter(range(len(rest)))
        i = 0
        while i < len(rest):
            if rest[i] == "--wire" and i + 1 < len(rest):
                wires.append(rest[i + 1]); i += 2; continue
            if rest[i] == "--update":
                update = True; i += 1; continue
            positional.append(rest[i]); i += 1
        if len(positional) != 1:
            print(__doc__.strip()); return 2
        lines, code = land(Path(argv[0]).resolve(), source, (source / positional[0]).resolve(), wires, update)
        for line in lines:
            print(line)
        return code
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
