"""Check that a project's framework set is one version: the hash in the opening marker equals the hash of the files on disk.

The framework set is the charter block plus the two skill folders that arrive with it from the
seed: .agents/skills/dev-procedure and .agents/skills/dev-pattern. The commit hook and the CI
workflows are not hashed, because a project adds its own gate lines to them; check_gates is what
fails when a framework gate is missing from them. The stamp in the opening marker counts revisions of that whole set, and the marker's
`set = sha256:...` is the hash of the files. A project that changed one of them without raising
the stamp, or that copied part of a newer set, fails here.

Usage:
  python3 framework_set.py <repo-root>            check, which is what the commit hook runs
  python3 framework_set.py <repo-root> --check    the same check
  python3 framework_set.py <repo-root> --write    raise the stamp by one when the hash changed, and write the stamp and the
                                                 hash into the opening marker and the seed template's header
  python3 framework_set.py <repo-root> --list     print every file of the set with its own hash, to find which one differs

Owning procedure skill: author-agents-md. FAIL labels:
  set-missing     the opening marker carries no `set =` hash - run with --write
  set-mismatch    the hash of the files on disk is not the hash in the marker: a framework file changed without a stamp - run with --write in the same commit, or restore the file; --list shows each file's hash
  stamp-mismatch  the seed template's Version is not the marker's stamp: the block and the skills came from different versions - upgrade the whole set
  set-template    the seed template's Set line is not the marker's hash - run with --write
  set-path        a folder of the set is missing from this repository
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

SET_DIRS = (".agents/skills/dev-procedure", ".agents/skills/dev-pattern")
SEED_REL = ".agents/skills/dev-pattern/charter-format/assets/framework-charter.md.tmpl"
CHARTER = Path("AGENTS.md")
SKIP_DIRS = {"__pycache__", ".pytest_cache"}

MARKER_RE = re.compile(r"<!--\s*adhd:framework-charter v(\d+)\b[^>]*?-->", re.S)
MARKER_STAMP_RE = re.compile(r"(adhd:framework-charter v)(\d+)")
MARKER_SET_RE = re.compile(r"set = sha256:[0-9a-f]{64}")
MARKER_INSERT = " | set = {hash} | verbatim framework block"
VERSION_RE = re.compile(r"^(Version: )v(\d+)\.", re.M)
TEMPLATE_SET_RE = re.compile(r"^Set: sha256:[0-9a-f]{64}\. .*$", re.M)
TEMPLATE_SET_LINE = (
    "Set: {hash}. The hash of every file under .agents/skills/dev-procedure and .agents/skills/dev-pattern, "
    "written by framework_set.py and never by hand."
)
# The seed template carries the stamp and the hash in its own header, so those two values are
# blanked before the file is hashed; otherwise the hash would depend on itself.
NORMALISE_VERSION = re.compile(rb"(?m)^Version: v\d+\.")
NORMALISE_SET = re.compile(rb"Set: sha256:[0-9a-f]{64}")


def _files(repo: Path) -> tuple[list[Path], list[str]]:
    """Every file of the set, sorted by path, and the folders that are missing."""
    found: list[Path] = []
    missing: list[str] = []
    for rel in SET_DIRS:
        folder = repo / rel
        if not folder.is_dir():
            missing.append(rel)
            continue
        for path in sorted(folder.rglob("*")):
            if path.is_file() and not path.is_symlink() and not SKIP_DIRS.intersection(path.parts):
                if path.suffix != ".pyc":
                    found.append(path)
    return sorted(found), missing


def _content(repo: Path, path: Path) -> bytes:
    data = path.read_bytes()
    if path.relative_to(repo).as_posix() == SEED_REL:
        data = NORMALISE_VERSION.sub(b"Version: vN.", data)
        data = NORMALISE_SET.sub(b"Set: sha256:H", data)
    return data


def set_hash(repo: Path) -> tuple[str, list[Path]]:
    files, missing = _files(repo)
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(repo).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(_content(repo, path))
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest(), files + [repo / rel for rel in missing]


def _marker(text: str) -> tuple[str | None, int]:
    match = MARKER_RE.search(text)
    if not match:
        return None, 0
    return match.group(0), text.count("\n", 0, match.start()) + 1


def check(repo: Path) -> list[str]:
    findings: list[str] = []
    charter = repo / CHARTER
    text = charter.read_text(encoding="utf-8")
    marker, line = _marker(text)
    where = f"{CHARTER}:{line}"
    if marker is None:
        return findings  # a missing block is check_agents_md's finding, not this one's
    held = re.search(r"set = (sha256:[0-9a-f]{64})", marker)
    stamp = re.search(r"adhd:framework-charter v(\d+)", marker)
    computed, paths = set_hash(repo)
    missing = [p for p in paths if not p.exists()]
    for path in missing:
        findings.append(f"FAIL set-path {path.relative_to(repo)}: a folder of the framework set is missing - "
                        "restore it from the seed template, or upgrade the whole set")
    if held is None:
        findings.append(f"FAIL set-missing {where}: the opening marker carries no set hash - run "
                        "`python3 .agents/skills/dev-procedure/author-agents-md/scripts/framework_set.py . --write`")
    elif held.group(1) != computed:
        findings.append(f"FAIL set-mismatch {where}: the files on disk hash to {computed} and the marker says "
                        f"{held.group(1)} - a framework file changed without a stamp: run framework_set.py . --write "
                        "in the same commit, or restore the file; --list shows each file's hash")
    seed = repo / SEED_REL
    if seed.is_file():
        seed_text = seed.read_text(encoding="utf-8")
        version = VERSION_RE.search(seed_text)
        version_line = seed_text.count("\n", 0, version.start()) + 1 if version else 0
        if version and stamp and version.group(2) != stamp.group(1):
            findings.append(f"FAIL stamp-mismatch {SEED_REL}:{version_line}: the seed template is at v{version.group(2)} "
                            f"and the marker at v{stamp.group(1)} - the block and the skills came from different "
                            "versions; upgrade the whole set")
        template_set = TEMPLATE_SET_RE.search(seed_text)
        if held is not None and template_set is None:
            findings.append(f"FAIL set-template {SEED_REL}:{version_line}: the seed template has no Set line - run "
                            "framework_set.py . --write")
        elif held is not None and template_set is not None:
            template_hash = re.search(r"sha256:[0-9a-f]{64}", template_set.group(0)).group(0)
            if template_hash != held.group(1):
                findings.append(f"FAIL set-template {SEED_REL}:{version_line}: the seed template's Set line says "
                                f"{template_hash} and the marker says {held.group(1)} - run framework_set.py . --write")
    return findings


def write(repo: Path) -> list[str]:
    """Rewrite the stamp and the hash in the marker and in the template's header. Returns what it did."""
    charter = repo / CHARTER
    text = charter.read_text(encoding="utf-8")
    marker, _ = _marker(text)
    if marker is None:
        return ["ERROR: the root charter has no framework marker - nothing to write"]
    computed, _ = set_hash(repo)
    held = re.search(r"set = (sha256:[0-9a-f]{64})", marker)
    stamp = re.search(r"adhd:framework-charter v(\d+)", marker)
    number = int(stamp.group(1)) if stamp else 0
    changed = held is None or held.group(1) != computed
    if changed:
        number += 1
    new_marker = MARKER_STAMP_RE.sub(lambda m: m.group(1) + str(number), marker, count=1)
    if MARKER_SET_RE.search(new_marker):
        new_marker = MARKER_SET_RE.sub("set = " + computed, new_marker, count=1)
    else:
        new_marker = new_marker.replace(" | verbatim framework block", MARKER_INSERT.format(hash=computed), 1)
    text = text.replace(marker, new_marker, 1)
    charter.write_text(text, encoding="utf-8")
    seed = repo / SEED_REL
    seed_text = seed.read_text(encoding="utf-8")
    if VERSION_RE.search(seed_text):
        seed_text = VERSION_RE.sub(lambda m: m.group(1) + "v" + str(number) + ".", seed_text, count=1)
    if TEMPLATE_SET_RE.search(seed_text):
        seed_text = TEMPLATE_SET_RE.sub(TEMPLATE_SET_LINE.format(hash=computed), seed_text, count=1)
    elif VERSION_RE.search(seed_text):
        seed_text = VERSION_RE.sub(lambda m: m.group(0) + "\n" + TEMPLATE_SET_LINE.format(hash=computed), seed_text, count=1)
    seed.write_text(seed_text, encoding="utf-8")
    # Writing the template's Set line changes a file of the set, so the hash is taken again until
    # it is stable; the stamp is raised once, for the change the caller made.
    for _ in range(4):
        again, _ = set_hash(repo)
        if again == computed:
            break
        for path in (charter, seed):
            path.write_text(path.read_text(encoding="utf-8").replace(computed, again), encoding="utf-8")
        computed = again
    verb = "raised the stamp to" if changed else "kept the stamp at"
    return [f"framework_set: {verb} v{number} and wrote {computed} into {CHARTER} and {SEED_REL}"]


def main(argv: list[str]) -> int:
    args = [a for a in argv if a.startswith("--")]
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) != 1 or not set(args) <= {"--check", "--write", "--list"} or len(args) > 1:
        print(__doc__.strip())
        return 2
    repo = Path(rest[0]).resolve()
    if not repo.is_dir():
        print(f"error: {rest[0]} does not exist")
        return 2
    if "--write" in args:
        for line in write(repo):
            print(line)
        return 0
    if "--list" in args:
        files, missing = _files(repo)
        for path in files:
            digest = hashlib.sha256(_content(repo, path)).hexdigest()
            print(f"sha256:{digest}  {path.relative_to(repo).as_posix()}")
        for rel in missing:
            print(f"MISSING  {rel}")
        return 0
    findings = check(repo)
    for line in findings:
        print(line)
    print(f"framework_set: checked 1 framework set, {len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
