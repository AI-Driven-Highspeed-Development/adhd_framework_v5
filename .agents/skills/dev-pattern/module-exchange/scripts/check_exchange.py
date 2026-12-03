#!/usr/bin/env python3
"""check_exchange.py - the gate of the module-exchange pattern skill.

It checks the two committed files of a module exchange: adhd.lock at the
repository root, which pins every imported module, and every list.toml in a
module folder, which curates published modules for others to find. The
manifest and the signed subtree travel with a release and never sit in this
repository, so their rules are review's job.

FAIL labels:
  lock-parse       adhd.lock is not valid TOML
  lock-shape       adhd.lock holds keys other than [[import]] entries
  lock-key         an entry carries an unknown key
  lock-path        an entry's path is not a module path under modules/, or an entry file
                    modules/_entries/e_<name>.py
  lock-missing     an entry's path names nothing in the tree
  lock-stamp       an entry's stamp is not a framework stamp like v35
  lock-hash        an entry's hash is not sha256 with 64 hex characters, or the key it names is not
  lock-skill-shape a skill an entry lists is not a skill folder path
  lock-skill-missing  a skill an entry lists is not in the tree
  lock-wire        an entry's wires name a module the tree does not hold
  list-parse       a list.toml is not valid TOML
  list-shape       a list.toml holds keys other than [[module]] entries
  list-key         an entry carries an unknown key
  list-path        an entry carries a path - where a module lands is the importer's choice
  list-name        an entry's name is not a module name like m_office
  list-version     an entry's version is not an integer
  list-stamp       an entry's stamp is not a framework stamp like v35
  list-fingerprint an entry's key is not sha256 with 64 hex characters

Usage: python3 check_exchange.py <repo-root>
"""
from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

STAMP_RE = re.compile(r"^v[0-9]+$")
FINGERPRINT_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
MODULE_NAME_RE = re.compile(r"^[mxblc]_[a-z0-9_]+$")
GROUPS = {"_libraries": "l_", "_contracts": "c_"}
LOCK_KEYS = {"from", "path", "stamp", "hash", "key", "wires", "skills"}
SKILL_PATH_RE = re.compile(r"^\.agents/skills/[a-z]+-(pattern|procedure)/[a-z0-9-]+$")
LIST_KEYS = {"name", "says", "from", "version", "stamp", "key"}


def module_path(path: str) -> bool:
    """A module directory under modules/: every component a module name, or one
    library or contract under its grouping folder."""
    parts = path.strip("/").split("/")
    if len(parts) < 2 or parts[0] != "modules":
        return False
    if parts[1] == "_entries":
        # An entry is one file under modules/_entries/, named e_<name>.py; it has no directory.
        return len(parts) == 3 and bool(re.match(r"e_[a-z0-9_]+\.py$", parts[2]))
    if parts[1] in GROUPS:
        return len(parts) == 3 and parts[2].startswith(GROUPS[parts[1]]) \
            and bool(MODULE_NAME_RE.match(parts[2]))
    return all(MODULE_NAME_RE.match(part) for part in parts[1:])


def check_lock(root: Path, findings: list[str]) -> int:
    lock = root / "adhd.lock"
    if not lock.is_file():
        return 0
    rel = str(lock.relative_to(root))
    try:
        data = tomllib.loads(lock.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        line = f":{error.lineno}" if getattr(error, "lineno", None) else ""
        findings.append(f"FAIL lock-parse {rel}{line}: {error.msg} - fix the TOML so the file parses")
        return 1
    unknown = [k for k in data if k != "import"]
    for key in unknown:
        findings.append(f"FAIL lock-shape {rel}: key '{key}' is not an [[import]] entry - "
                        f"adhd.lock holds nothing but pinned imports")
    entries = data.get("import", [])
    if not isinstance(entries, list):
        entries = [entries]
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            findings.append(f"FAIL lock-shape {rel}: import {index} is not a table - "
                            f"write one [[import]] block per module")
            continue
        where = f"{rel} import {index}"
        for key in sorted(set(entry) - LOCK_KEYS):
            findings.append(f"FAIL lock-key {where}: unknown key '{key}' - remove it; "
                            f"an entry holds from, path, stamp and hash, and may hold key, wires and skills")
        path = entry.get("path")
        if not isinstance(path, str) or not module_path(path):
            findings.append(f"FAIL lock-path {where}: {path!r} is not a module path - "
                            f"write modules/<m_name>/... where every part is a module name, or "
                            f"modules/_libraries/<l_name> or modules/_contracts/<c_name>, or the one file "
                            f"of an entry, modules/_entries/e_<name>.py")
        elif not (root / path).exists():
            findings.append(f"FAIL lock-missing {where}: {path} is not in the tree - either "
                            f"land the subtree at the pinned path or remove the entry")
        stamp = entry.get("stamp")
        if not isinstance(stamp, str) or not STAMP_RE.match(stamp):
            findings.append(f"FAIL lock-stamp {where}: stamp {stamp!r} is not a framework "
                            f"stamp - write the charter stamp of the landing, like v36")
        for field in ("hash", "key"):
            value = entry.get(field)
            if field == "key" and value is None:
                continue  # a landing from a checkout the owner controls names no publisher
            if not isinstance(value, str) or not FINGERPRINT_RE.match(value.split(" - ")[0]):
                findings.append(f"FAIL lock-hash {where}: {field} is not sha256 with 64 hex "
                                f"characters - record the release hash in full, and the publisher "
                                f"key fingerprint when the entry names one")
        skills = entry.get("skills", [])
        if not isinstance(skills, list):
            skills = [skills]
        for skill in skills:
            if not isinstance(skill, str) or not SKILL_PATH_RE.match(skill):
                findings.append(f"FAIL lock-skill-shape {where}: skill {skill!r} is not a skill folder "
                                f"path - write .agents/skills/<area>-<pattern|procedure>/<name>")
            elif not (root / skill / "SKILL.md").is_file():
                findings.append(f"FAIL lock-skill-missing {where}: skill {skill} is not in the tree - "
                                f"land it with the module, or remove it from the entry")
        wires = entry.get("wires", [])
        if not isinstance(wires, list):
            wires = [wires]
        for wire in wires:
            if not isinstance(wire, str) or not module_path(wire):
                findings.append(f"FAIL lock-wire {where}: wire {wire!r} is not a module path")
            elif not (root / wire).is_dir():
                findings.append(f"FAIL lock-wire {where}: wire {wire} is not in the tree - "
                                f"a landed binding imports it; land it or drop the wire")
    return 1


def check_lists(root: Path, findings: list[str]) -> int:
    count = 0
    modules_dir = root / "modules"
    if not modules_dir.is_dir():
        return 0
    for path in sorted(modules_dir.rglob("list.toml")):
        if not path.is_file():
            continue
        count += 1
        rel = str(path.relative_to(root))
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            line = f":{error.lineno}" if getattr(error, "lineno", None) else ""
            findings.append(f"FAIL list-parse {rel}{line}: {error.msg} - fix the TOML so the file parses")
            continue
        for key in [k for k in data if k != "module"]:
            findings.append(f"FAIL list-shape {rel}: key '{key}' is not a [[module]] entry - "
                            f"a list holds nothing but curated modules")
        entries = data.get("module", [])
        if not isinstance(entries, list):
            entries = [entries]
        for index, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict):
                findings.append(f"FAIL list-shape {rel}: module {index} is not a table - "
                                f"write one [[module]] block per curated module")
                continue
            where = f"{rel} module {index}"
            for key in sorted(set(entry) - LIST_KEYS):
                findings.append(f"FAIL list-key {where}: unknown key '{key}' - remove it; "
                                f"an entry holds name, says, from, version, stamp and key")
            if "path" in entry:
                findings.append(f"FAIL list-path {where}: a list entry carries no path - "
                                f"where a module lands is the importer's decision")
            name = entry.get("name")
            if not isinstance(name, str) or not MODULE_NAME_RE.match(name):
                findings.append(f"FAIL list-name {where}: name {name!r} is not a module name - "
                                f"write the published module's name, like m_office")
            version = entry.get("version")
            if not isinstance(version, int) or isinstance(version, bool):
                findings.append(f"FAIL list-version {where}: version {version!r} is not an "
                                f"integer - write the curated release's version number")
            stamp = entry.get("stamp")
            if not isinstance(stamp, str) or not STAMP_RE.match(stamp):
                findings.append(f"FAIL list-stamp {where}: stamp {stamp!r} is not a framework "
                                f"stamp - write the minimum stamp the module's charter needs")
            key = entry.get("key")
            if not isinstance(key, str) or not FINGERPRINT_RE.match(key.split(" - ")[0]):
                findings.append(f"FAIL list-fingerprint {where}: key is not sha256 with 64 hex "
                                f"characters - record the publisher's key fingerprint in full")
    return count


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    root = Path(argv[1]).resolve()
    findings: list[str] = []
    locks = check_lock(root, findings)
    lists = check_lists(root, findings)
    for line in findings:
        print(line)
    print(f"check_exchange: checked {locks} lock file(s), {lists} list file(s), "
          f"{len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
