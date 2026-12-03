#!/usr/bin/env python3
"""check_gates.py - the gate of the skill-format pattern skill, for the
metadata.gates field of every SKILL.md and the suite that runs what it names.

Fails when:

1. A metadata.gates entry names no runnable script, by one strict rule:
   <skill>/scripts/<gate>.py|.sh. The literal value "review" is legal and
   resolves to nothing by design - it declares that the skill's output is a
   judgement no script can make.
2. A gate script exists but no suite runs it - a checker nothing invokes
   catches nothing, yet its presence suggests the rule is enforced. The suite
   is the commit hook plus CI.
3. The commit hook runs a script under a procedure skill as a gate, other
   than in --check mode. A gate inspects a finished thing, so it lives in
   that thing's pattern skill; a procedure's own tool - a generator - is run
   by the hook only to compare its output.
4. hook-line: a line of the commit hook that runs a skill script does not
   end in '|| fail=1', so a failing gate would stop the gates after it from
   running, or pass silently.
5. workflow: a CI workflow names a script the commit hook runs. The suite is
   listed once, in the hook, and CI runs the hook.
6. stdlib: a script the suite runs imports something outside the Python
   standard library, other than a file beside it in the same scripts/
   folder. Gates run in a fresh clone before any environment is set up.
7. docstring: a script the suite runs from a pattern skill has a docstring
   that does not name that pattern skill, so a reader holding the script
   cannot find the rules it enforces.
8. orphan-skill: a skill declares metadata.module naming a module path that
   does not exist in the repository - the module was removed or never landed
   while its bound skill was left behind.
9. hook-missing: a commit hook line invokes a skill script whose file does
   not exist in the repository.

Contracts shared with all gates: stdlib only; exit 0 = clean; FAIL lines
explain and point home.

Usage: python3 check_gates.py <repo-root>
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

SKILLS_ROOT = ".agents/skills"
SUITE_FILES = (".githooks/pre-commit",)
GATE_SCRIPT_HINT = "a gate must be a runnable script under skills/, or the literal 'review'"
GATE_REVIEW = "review"
GATES_RE = re.compile(r"^\s+gates:\s*\"?([^\"\n]+)\"?", re.M)
MODULE_RE = re.compile(r"^\s+module:\s*\"?([^\"\n]+)\"?", re.M)
HOOK_SCRIPT_RE = re.compile(r"(\.agents/skills/([a-z]+)-(procedure|pattern)/[^\s/]+/scripts/\S+)([^\n]*)")
FAIL_SUFFIX = "|| fail=1"


def named_gates(md: Path) -> list[str]:
    meta = re.search(r"^metadata:\n((?:  .+\n)+)", md.read_text(encoding="utf-8"), re.M)
    gm = GATES_RE.search(meta.group(1)) if meta else None
    return [g.strip() for g in gm.group(1).split(",") if g.strip()] if gm else []


def bound_module(md: Path) -> str | None:
    meta = re.search(r"^metadata:\n((?:  .+\n)+)", md.read_text(encoding="utf-8"), re.M)
    mm = MODULE_RE.search(meta.group(1)) if meta else None
    return mm.group(1).strip() if mm and mm.group(1).strip() else None


def suite_text(repo: Path) -> str:
    """Everything that runs gates: the commit hook and every CI workflow."""
    parts = []
    for rel in SUITE_FILES:
        f = repo / rel
        if f.is_file():
            parts.append(f.read_text(encoding="utf-8"))
    wf = repo / ".github" / "workflows"
    if wf.is_dir():
        parts += [f.read_text(encoding="utf-8") for f in sorted(wf.glob("*.yml"))]
        parts += [f.read_text(encoding="utf-8") for f in sorted(wf.glob("*.yaml"))]
    return "\n".join(parts)


def resolve_gate(repo: Path, gate: str) -> Path | None:
    """One resolution rule, stated once here and mirrored in the registry
    generator's report: <any skill>/scripts/<gate>.py or .sh."""
    for ext in (".py", ".sh"):
        hits = sorted((repo / SKILLS_ROOT).glob(f"*/*/scripts/{gate}{ext}"))
        if hits:
            return hits[0]
    return None


def check_resolution(repo: Path, skills: list[Path], violations: list[str]) -> list[tuple[Path, str, Path]]:
    """Returns every (skill, gate, script) that resolved, for the suite check."""
    claimed = []
    for md in skills:
        for gate in named_gates(md):
            if gate == GATE_REVIEW:
                continue  # declared review-only: honest, and nothing to resolve
            script = resolve_gate(repo, gate)
            if script is None:
                violations.append(f"FAIL gate {md.parent.relative_to(repo)}: metadata.gates names "
                                  f"'{gate}' with no script - {GATE_SCRIPT_HINT}")
            else:
                claimed.append((md, gate, script))
    return claimed


def check_suite_membership(repo: Path, claimed: list[tuple[Path, str, Path]], violations: list[str]) -> None:
    """Every gate script a skill names must actually be run by something."""
    if not claimed:
        return  # nothing claims a script, so there is nothing for a suite to run
    suite = suite_text(repo)
    if not suite:
        violations.append("FAIL suite .githooks/pre-commit: gate scripts exist but no suite "
                          "runs any of them")
        return
    for md, gate, script in claimed:
        if script.relative_to(repo).as_posix() not in suite:
            violations.append(f"FAIL suite {script.relative_to(repo)}: gate '{gate}' is named "
                              f"by {md.parent.name} but no suite runs it - add it to the "
                              f"commit hook or a CI workflow, or stop claiming it")


def check_gate_homes(repo: Path, violations: list[str]) -> None:
    """The one script a procedure may have the hook run is its own tool in
    --check mode: a generator comparing what it would write with what is
    committed."""
    hook = repo / SUITE_FILES[0]
    if not hook.is_file():
        return
    for m in HOOK_SCRIPT_RE.finditer(hook.read_text(encoding="utf-8")):
        path, kind, rest = m.group(1), m.group(3), m.group(4)
        if kind == "procedure" and "--check" not in rest.split():
            violations.append(f"FAIL gate-home {path}: the commit hook runs a procedure skill's script "
                              f"as a gate - a check belongs in the pattern skill for the thing it "
                              f"checks; a procedure's own tool runs here only as '--check'")


def workflow_files(repo: Path) -> list[Path]:
    wf = repo / ".github" / "workflows"
    return sorted(list(wf.glob("*.yml")) + list(wf.glob("*.yaml"))) if wf.is_dir() else []


def check_suite_shape(repo: Path, violations: list[str]) -> None:
    """The hook keeps going after a failure, and CI runs the hook rather than
    listing the gates a second time."""
    hook = repo / SUITE_FILES[0]
    if not hook.is_file():
        return
    hook_scripts = set()
    for n, line in enumerate(hook.read_text(encoding="utf-8").splitlines(), 1):
        m = HOOK_SCRIPT_RE.search(line)
        if not m or line.lstrip().startswith("#"):
            continue
        hook_scripts.add(m.group(1))
        if not (repo / m.group(1)).is_file():
            violations.append(f"FAIL hook-missing {SUITE_FILES[0]}:{n}: {m.group(1)} does not exist - "
                              f"remove the stale hook line or restore the skill")
        if not line.rstrip().endswith(FAIL_SUFFIX):
            violations.append(f"FAIL hook-line {SUITE_FILES[0]}:{n}: a gate line ends in "
                              f"'{FAIL_SUFFIX}', so every gate runs even after one fails")
    for wf in workflow_files(repo):
        for n, line in enumerate(wf.read_text(encoding="utf-8").splitlines(), 1):
            for script in hook_scripts:
                if script in line:
                    violations.append(f"FAIL workflow {wf.relative_to(repo)}:{n}: names {script}, "
                                      f"which the commit hook runs - CI runs "
                                      f"'bash {SUITE_FILES[0]}' and lists no gate itself")


def check_suite_scripts(repo: Path, violations: list[str]) -> None:
    """Every Python script the suite runs imports only the standard library,
    and one owned by a pattern skill names that skill in its docstring."""
    found = {m.group(1): m.group(3) for m in HOOK_SCRIPT_RE.finditer(suite_text(repo))
             if m.group(1).endswith(".py")}
    allowed = set(sys.stdlib_module_names) | {"__future__"}
    for rel, kind in sorted(found.items()):
        path = repo / rel
        if not path.is_file():
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as e:
            violations.append(f"FAIL stdlib {rel}:{e.lineno}: cannot parse - {e.msg}")
            continue
        owner = Path(rel).parts[3]
        if kind == "pattern" and owner not in (ast.get_docstring(tree) or ""):
            violations.append(f"FAIL docstring {rel}: the docstring does not name {owner}, the "
                              f"pattern skill whose rules this script enforces")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if top not in allowed and not (path.parent / f"{top}.py").is_file():
                    violations.append(f"FAIL stdlib {rel}:{node.lineno}: imports {name}, which is "
                                      f"not in the Python standard library - gates run in a fresh "
                                      f"clone before any environment is installed")


def check_bound_modules(repo: Path, skills: list[Path], violations: list[str]) -> None:
    """Every skill that binds to a module via metadata.module must sit beside
    that module in the repository."""
    for md in skills:
        mod = bound_module(md)
        if mod and not (repo / mod).exists():
            violations.append(f"FAIL orphan-skill {md.parent.relative_to(repo)}: metadata.module "
                              f"names {mod}, which is not in the tree - land {mod} or remove this "
                              f"orphaned skill")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    skills = sorted((repo / SKILLS_ROOT).glob("*/*/SKILL.md"))
    violations: list[str] = []
    claimed = check_resolution(repo, skills, violations)
    check_suite_membership(repo, claimed, violations)
    check_gate_homes(repo, violations)
    check_suite_shape(repo, violations)
    check_suite_scripts(repo, violations)
    check_bound_modules(repo, skills, violations)
    for line in violations:
        print(line)
    print(f"check_gates: {len(skills)} skill(s), {len(claimed)} gate script(s) named, "
          f"{len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
