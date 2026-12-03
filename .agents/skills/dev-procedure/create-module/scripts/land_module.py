"""Land a module from another repository into this one, pin one for review, unland one, or check that nothing landed was edited.

Import copies a published module subtree into this repository's `modules/` tree as ordinary source, and records the
copy in `adhd.lock`. The skills bound to the subtree - non-`dev-*` pattern or procedure skills whose `metadata.module`
names the subtree (or a module inside it), pattern skills whose `applies-to` matches a file inside it, plus any
non-`dev-*` skills they require - travel with it on land, update and unland. The commit hook runs the check, which
fails as soon as a landed subtree differs from the hash in its entry or its bound skills drift from the entry.

A landing comes from a checkout of a repository the owner controls, at its current commit. An entry that names a
publisher key is refused: signature checking is not built, and a landed release from another publisher waits for it.

Usage:
  python3 land_module.py <repo-root> --check                      the check, which is what the commit hook runs
  python3 land_module.py <source-repo> pin <module-path>          print the hash and the bound skills of a subtree, to review before a landing

<module-path> is the subtree's path in the source tree: modules/<name>/..., modules/_libraries/<l_name>,
modules/_contracts/<c_name>, or modules/_entries/e_<name>.py.
  python3 land_module.py <target-repo> land --from <source-repo> <module-path> [--wire <module-path> ...] [--update]
                                                                   copy or update the subtree and its bound skills, write the entry, sync the hook lines
  python3 land_module.py <target-repo> unland <module-path>       USER-ONLY: remove a landed module, its unshared skills, its hook lines and its lock entry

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
from collections import deque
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
MODULE = re.compile(r"^[ \t]*module:\s*\"?([^\"\n]+)\"?\s*$", re.M)
REQUIRES = re.compile(r"^[ \t]*requires:\s*\"?([^\"\n]+)\"?\s*$", re.M)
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


def _front_field(front: str, pattern: re.Pattern[str]) -> str:
    match = pattern.search(front)
    return match.group(1).strip() if match else ""


def bound_skills(repo: Path, subtree: Path) -> list[str]:
    """Non-dev skills of `repo` bound to `subtree` by `metadata.module` or pattern `applies-to`,
    plus the transitive closure of non-dev skills listed in their `requires`."""
    rel_subtree = subtree.relative_to(repo).as_posix()
    rel_files = [p.relative_to(repo).as_posix() for p in _tree_files(subtree)]
    by_name: dict[str, tuple[str, list[str]]] = {}
    direct: list[str] = []
    for skill in sorted((repo / SKILLS).glob("*/*/SKILL.md")):
        cat = skill.parent.parent.name
        if cat.startswith("dev-"):
            continue  # the framework's own skills arrive with the framework set, never with a module
        front_match = FRONT.search(skill.read_text(encoding="utf-8"))
        if not front_match:
            continue
        front = front_match.group(1)
        rel_skill = skill.parent.relative_to(repo).as_posix()
        reqs = [r.strip() for r in _front_field(front, REQUIRES).split(",") if r.strip()]
        by_name[skill.parent.name] = (rel_skill, reqs)
        mod = _front_field(front, MODULE)
        globs = [g.strip() for g in _front_field(front, APPLIES).split(",") if g.strip()] if cat.endswith("-pattern") else []
        mod_hit = bool(mod) and (mod == rel_subtree or mod.startswith(rel_subtree + "/"))
        glob_hit = any(PurePosixPath(rel).match(glob) for glob in globs for rel in rel_files)
        if mod_hit or glob_hit:
            direct.append(skill.parent.name)
    seen: set[str] = set()
    queue: deque[str] = deque(direct)
    while queue:
        name = queue.popleft()
        if name in seen or name not in by_name:
            continue
        seen.add(name)
        for req in by_name[name][1]:
            if req in by_name and req not in seen:
                queue.append(req)
    return sorted(by_name[name][0] for name in seen)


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
    skills = bound_skills(source, module)
    lines = [f"hash  = \"{tree_hash(module)}\"", f"skills = {skills}",
             f"commit = {_git(source, 'rev-parse', 'HEAD')}", f"path   = {rel}"]
    dirty = _git(source, "status", "--porcelain", "--", rel, *skills)
    if dirty:
        lines.append("REFUSED: the subtree or its bound skills have uncommitted changes in the source - commit them before a landing")
    return lines


def _lock_text(text: str, rel: str, entry_lines: list[str]) -> str:
    for raw, table in _entries(text):
        if table.get("path") == rel:
            replacement = "\n".join(entry_lines) + ("\n\n" if raw.endswith("\n\n") else "\n")
            return text.replace(raw, replacement, 1)
    head = "" if text.strip() else LOCK_HEAD
    return text.rstrip("\n") + ("\n\n" if text.strip() else "") + head + "\n".join(entry_lines) + "\n"


def _remove_lock_entry(text: str, rel: str) -> str:
    entries = _entries(text)
    kept = [raw.strip("\n") for raw, table in entries if table.get("path") != rel]
    if not kept:
        return ""
    return LOCK_HEAD + "\n\n".join(kept) + "\n"


def _owned_gate_scripts(repo: Path, skills: list[str]) -> list[str]:
    """Gate scripts physically owned by `skills` (inside each skill's own scripts/ folder)."""
    scripts: list[str] = []
    for skill in skills:
        md = repo / skill / "SKILL.md"
        if not md.is_file():
            continue
        front = FRONT.search(md.read_text(encoding="utf-8"))
        found = GATES.search(front.group(1)) if front else None
        for gate in [g.strip() for g in (found.group(1).split(",") if found else [])
                     if g.strip() and g.strip() != "review"]:
            for ext in (".py", ".sh"):
                candidate = repo / skill / "scripts" / f"{gate}{ext}"
                if candidate.is_file():
                    rel = candidate.relative_to(repo).as_posix()
                    if rel not in scripts:
                        scripts.append(rel)
                    break
    return scripts


def _source_hook_map(source: Path) -> dict[str, str]:
    """Map each skill script path invoked in `source`'s pre-commit hook to its full hook line."""
    hook = source / HOOK
    if not hook.is_file():
        return {}
    mapping: dict[str, str] = {}
    for line in hook.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = re.search(r"(\.agents/skills/[a-z]+-(?:procedure|pattern)/[^\s/]+/scripts/\S+)", stripped)
        if match:
            mapping.setdefault(match.group(1), stripped)
    return mapping


def _sync_hooks(target: Path, source: Path | None, add_scripts: list[str],
                drop_scripts: list[str]) -> tuple[int, int]:
    """Add or update lines for `add_scripts` and remove lines for `drop_scripts` in `target`'s pre-commit hook.
    Returns (added_or_updated_count, removed_count)."""
    hook = target / HOOK
    if not hook.is_file():
        return 0, 0
    source_lines = _source_hook_map(source) if source else {}
    lines = hook.read_text(encoding="utf-8").split("\n")
    drop_set = set(drop_scripts)
    removed = 0
    kept_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and any(s in stripped for s in drop_set):
            removed += 1
            continue
        kept_lines.append(line)
    lines = kept_lines
    added = 0
    to_insert: list[str] = []
    for script in add_scripts:
        desired = source_lines.get(script, f"python3 {script} . || fail=1")
        existing_idx = next(
            (i for i, l in enumerate(lines)
             if l.strip() and not l.strip().startswith("#") and script in l),
            None,
        )
        if existing_idx is not None:
            if lines[existing_idx].strip() != desired:
                lines[existing_idx] = desired
                added += 1
        else:
            to_insert.append(desired)
            added += 1
    if to_insert:
        fail_indices = [i for i, l in enumerate(lines) if l.rstrip().endswith("|| fail=1")]
        insert_at = fail_indices[-1] + 1 if fail_indices else len(lines)
        lines[insert_at:insert_at] = to_insert
    if added or removed:
        hook.write_text("\n".join(lines), encoding="utf-8")
    return added, removed


def land(target: Path, source: Path, module: Path, wires: list[str], update: bool) -> tuple[list[str], int]:
    """Returns what to print and the exit code. Nothing is written unless every check passes."""
    rel = module.relative_to(source).as_posix()
    if not _is_module(module):
        return [f"REFUSED: {rel} in the source is neither a module directory with its own AGENTS.md nor an "
                "entry file under modules/_entries/"], 1
    skills = bound_skills(source, module)
    if _git(source, "status", "--porcelain", "--", rel, *skills):
        return ["REFUSED: the subtree or its bound skills have uncommitted changes in the source - "
                "commit them before a landing"], 1
    dest = target / rel
    lock = target / LOCK
    text = lock.read_text(encoding="utf-8") if lock.is_file() else ""
    entries = _entries(text)
    known = next((t for _, t in entries if t.get("path") == rel), None)
    if known and known.get("key"):
        return ["REFUSED: the entry names a publisher key and signature checking is not built"], 1
    if dest.exists():
        if not update:
            return [f"REFUSED: {rel} already exists here - land again with --update to replace it"], 1
        if not known or known.get("hash") != tree_hash(dest):
            return [f"REFUSED: {rel} is on disk with no matching entry, or was edited by hand after it landed - "
                    "restore it before an update"], 1
    old_skills = set(known.get("skills", [])) if known else set()
    other_skills = {s for _, t in entries if t.get("path") != rel for s in t.get("skills", [])}
    for skill in skills:
        here = target / skill
        if here.exists() and tree_hash(here) != tree_hash(source / skill):
            if not (update and skill in old_skills and skill not in other_skills):
                return [f"REFUSED: {skill} is already here with different content - two publishers ship that name; "
                        "rename one at its source"], 1
    for wire in wires:
        if not (target / wire).exists():
            return [f"REFUSED: wire {wire} is not in this repository - land what the module imports first"], 1
    stamp = MARKER_STAMP.search((target / "AGENTS.md").read_text(encoding="utf-8"))
    held = tree_hash(module)
    dropped = sorted(s for s in (old_skills - set(skills)) if s not in other_skills) if update else []
    drop_scripts = _owned_gate_scripts(target, dropped)
    # everything passed: write
    if dest.exists():
        dest.unlink() if dest.is_file() else shutil.rmtree(dest)
    if module.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(module, dest)
    else:
        shutil.copytree(module, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    for skill in dropped:
        here = target / skill
        if here.exists():
            shutil.rmtree(here)
    for skill in skills:
        here = target / skill
        if here.exists():
            if tree_hash(here) != tree_hash(source / skill):
                shutil.rmtree(here)
                shutil.copytree(source / skill, here, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copytree(source / skill, here, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    entry = ["[[import]]", f"from  = \"{source}@{_git(source, 'rev-parse', 'HEAD')}\"", f"path  = \"{rel}\"",
             f"stamp = \"v{stamp.group(1) if stamp else 'n'}\"", f"hash  = \"{held}\""]
    if wires:
        entry.append("wires = [" + ", ".join(f"\"{w}\"" for w in wires) + "]")
    if skills:
        entry.append("skills = [" + ", ".join(f"\"{s}\"" for s in skills) + "]")
    lock.write_text(_lock_text(text, rel, entry), encoding="utf-8")
    add_scripts = _owned_gate_scripts(target, skills)
    remaining_drop = [s for s in drop_scripts if s not in add_scripts]
    added, removed = _sync_hooks(target, source, add_scripts, remaining_drop)
    hook_notes: list[str] = []
    if added:
        hook_notes.append(f"synced {added} line(s) in {HOOK}")
    if removed:
        hook_notes.append(f"removed {removed} line(s) from {HOOK}")
    out = [f"landed {rel} and {len(skills)} skill(s): {', '.join(skills) or 'none'}"]
    if dropped:
        out.append(f"removed {len(dropped)} unbound skill(s): {', '.join(dropped)}")
    out.append(f"wrote the entry in {LOCK}" + (" and " + ", ".join(hook_notes) if hook_notes else ""))
    out.append("next: regenerate REGISTRY.md and .gitignore, write the instance config the module's charter asks for, "
               "run the gate suite, and commit the landing on its own")
    return out, 0


def unland(target: Path, rel: str) -> tuple[list[str], int]:
    """USER-ONLY: remove a landed module, its unshared skills, their hook lines and its lock entry."""
    lock = target / LOCK
    if not lock.is_file():
        return [f"REFUSED: {LOCK} does not exist in {target}"], 1
    text = lock.read_text(encoding="utf-8")
    entries = _entries(text)
    known = next((t for _, t in entries if t.get("path") == rel), None)
    if not known:
        return [f"REFUSED: {rel} is not listed in {LOCK}"], 1
    for _, other in entries:
        if other.get("path") != rel and rel in other.get("wires", []):
            return [f"REFUSED: {other.get('path')} wires {rel} - unland {other.get('path')} first"], 1
    other_skills = {s for _, t in entries if t.get("path") != rel for s in t.get("skills", [])}
    owned_only = [s for s in known.get("skills", []) if s not in other_skills]
    drop_scripts = _owned_gate_scripts(target, owned_only)
    dest = target / rel
    if dest.exists():
        dest.unlink() if dest.is_file() else shutil.rmtree(dest)
    removed_skills: list[str] = []
    for skill in owned_only:
        here = target / skill
        if here.exists():
            shutil.rmtree(here)
            removed_skills.append(skill)
    _, removed_hooks = _sync_hooks(target, None, [], drop_scripts)
    new_lock = _remove_lock_entry(text, rel)
    if new_lock:
        lock.write_text(new_lock, encoding="utf-8")
    else:
        lock.unlink()
    out = [f"unlanded {rel} and removed {len(removed_skills)} skill(s): {', '.join(removed_skills) or 'none'}",
           f"updated {LOCK}" + (f" and removed {removed_hooks} line(s) from {HOOK}" if removed_hooks else ""),
           "next: regenerate REGISTRY.md, remove any unused config under project/config/, and run the gate suite"]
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
    if len(argv) == 3 and argv[1] == "unland":
        lines, code = unland(Path(argv[0]).resolve(), argv[2])
        for line in lines:
            print(line)
        return code
    if len(argv) >= 5 and argv[1] == "land" and argv[2] == "--from":
        source = Path(argv[3]).resolve()
        rest = argv[4:]
        wires: list[str] = []
        update = False
        positional: list[str] = []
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
