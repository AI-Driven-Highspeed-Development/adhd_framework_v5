#!/usr/bin/env python3
"""check_gitignore.py - the gate of the gitignore-format pattern skill.

Asks git, rather than parsing ignore rules itself, whether the repository
ignores what it must and tracks what it should. Fails when:

- required: .env or project/state/ is not ignored;
- tracked-ignored: a file git tracks matches an ignore rule - a rule only
  stops new files, so one committed before its rule stays published;
- config-ignored: anything under project/config/ is ignored;
- root-rule: a line of the root .gitignore names a path under modules/,
  project/playground/ or project/share/ - that rule belongs in a .gitignore
  inside the folder it applies to;
- placement: a nested .gitignore sits somewhere other than a module's own
  folder, a module's playground folder or a project/share/<kind>/ folder;
- escape: a nested .gitignore line uses '..', which git never matches.

Whether the framework block matches its seed is generate-gitignore's --check.
Walking the real repo skips paths containing assets/fixtures.

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_gitignore.py <repo-root>
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REQUIRED = (".env", "project/state/probe")
CONFIG_PROBE = "project/config/probe.toml"
NESTED_ONLY = ("modules/", "project/playground/", "project/share/")


def git(repo: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          input=stdin)


def ignored(repo: Path, paths: list[str]) -> set[str]:
    """Which of these paths the ignore rules match, tracked or not."""
    if not paths:
        return set()
    out = git(repo, "check-ignore", "--no-index", "--stdin", stdin="\n".join(paths) + "\n")
    return {ln for ln in out.stdout.splitlines() if ln}


MODULE_PREFIXES = ("m_", "x_", "b_", "l_", "c_")
GROUPS = ("_libraries", "_contracts")


def module_folder(parts: tuple[str, ...]) -> bool:
    """A module's own folder, given relative to modules/: every part a module
    name, or a library or contract under its grouping."""
    if parts and parts[0] in GROUPS:
        parts = parts[1:]
        if len(parts) != 1:
            return False
    return bool(parts) and all(p.startswith(MODULE_PREFIXES) for p in parts)


def placement_ok(folder: tuple[str, ...]) -> bool:
    if len(folder) >= 2 and folder[0] == "modules":
        return module_folder(folder[1:])
    if len(folder) >= 3 and folder[:2] == ("project", "playground"):
        return module_folder(folder[2:])
    return len(folder) == 3 and folder[:2] == ("project", "share")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    top = git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != repo:
        print(f"FAIL git {repo}: not the top of a git work tree - this gate asks git what it ignores")
        return 1
    walking_fixture = "assets/fixtures" in repo.as_posix()
    v: list[str] = []

    root = repo / ".gitignore"
    if not root.is_file():
        v.append("FAIL required .gitignore: the root .gitignore is missing - run "
                 "generate-gitignore's generator with --write")
    hits = ignored(repo, list(REQUIRED))
    for path in REQUIRED:
        if path not in hits:
            shown = path.replace("/probe", "/")
            v.append(f"FAIL required {shown}: not ignored - the framework block must ignore it, and "
                     f"no later line may un-ignore it")

    tracked = git(repo, "ls-files", "-ci", "--exclude-standard").stdout.splitlines()
    for path in tracked:
        if walking_fixture or "assets/fixtures" not in path:
            v.append(f"FAIL tracked-ignored {path}: tracked, yet an ignore rule matches it - "
                     f"remove it from the index with git rm --cached, or narrow the rule")

    config_files = [p for p in git(repo, "ls-files", "-co", "--", "project/config").stdout.splitlines()]
    for path in sorted(ignored(repo, [CONFIG_PROBE] + config_files)):
        shown = "project/config/" if path == CONFIG_PROBE else path
        v.append(f"FAIL config-ignored {shown}: instance config is committed and reviewed, so "
                 f"nothing under project/config/ is ever ignored")

    if root.is_file():
        for n, raw in enumerate(root.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip().lstrip("!").lstrip("/")
            prefix = next((p for p in NESTED_ONLY if line.startswith(p)), None)
            if line and not raw.lstrip().startswith("#") and prefix:
                v.append(f"FAIL root-rule .gitignore:{n}: '{raw.strip()}' names a path under "
                         f"{prefix} - put it in a .gitignore inside the folder it applies to")

    listed = git(repo, "ls-files", "-co", "--exclude-standard").stdout.splitlines()
    nested = sorted(p for p in listed if p.endswith("/.gitignore")
                    and (walking_fixture or "assets/fixtures" not in p))
    for path in nested:
        folder = tuple(path.split("/")[:-1])
        if not placement_ok(folder):
            v.append(f"FAIL placement {path}: a nested .gitignore sits in a module's own folder, "
                     f"in project/playground/<module_path>/, or in project/share/<kind>/")
        for n, raw in enumerate((repo / path).read_text(encoding="utf-8").splitlines(), 1):
            if not raw.lstrip().startswith("#") and ".." in raw.split("/"):
                v.append(f"FAIL escape {path}:{n}: '{raw.strip()}' - git never matches '..' in a "
                         f".gitignore; a rule for another folder goes in that folder's .gitignore")

    for line in v:
        print(line)
    print(f"check_gitignore: {len(nested)} nested .gitignore file(s), {len(v)} violation(s)")
    return 1 if v else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
