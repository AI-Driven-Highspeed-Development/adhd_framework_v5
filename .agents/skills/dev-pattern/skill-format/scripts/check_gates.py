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

Contracts shared with all gates: stdlib only; exit 0 = clean; FAIL lines
explain and point home.

Usage: python3 check_gates.py <repo-root>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKILLS_ROOT = ".agents/skills"
SUITE_FILES = (".githooks/pre-commit",)
GATE_SCRIPT_HINT = "a gate must be a runnable script under skills/, or the literal 'review'"
GATE_REVIEW = "review"
GATES_RE = re.compile(r"^\s+gates:\s*\"?([^\"\n]+)\"?", re.M)
HOOK_SCRIPT_RE = re.compile(r"(\.agents/skills/([a-z]+)-(procedure|pattern)/[^\s/]+/scripts/\S+)([^\n]*)")


def named_gates(md: Path) -> list[str]:
    meta = re.search(r"^metadata:\n((?:  .+\n)+)", md.read_text(encoding="utf-8"), re.M)
    gm = GATES_RE.search(meta.group(1)) if meta else None
    return [g.strip() for g in gm.group(1).split(",") if g.strip()] if gm else []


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
    for line in violations:
        print(line)
    print(f"check_gates: {len(skills)} skill(s), {len(claimed)} gate script(s) named, "
          f"{len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
