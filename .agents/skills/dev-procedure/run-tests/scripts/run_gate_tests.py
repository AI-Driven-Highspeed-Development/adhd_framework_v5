#!/usr/bin/env python3
"""run_gate_tests.py - the tests for the gates themselves.

Every claim that work is finished cites gate output, so an untested gate is
worse than no gate: it may report clean while checking nothing, and everyone
would still cite it. Each case below points a gate at a fixture with a known planted
violation and asserts that it fails for the right reason, plus a clean case
asserting it passes when nothing is wrong.

Fixtures come in two shapes. Small ones are committed under the owning
skill's assets/fixtures/ - readable, reviewable, and lintable by pointing
the gate at them by hand. Ones that would need a copy of the framework seed
or of another gate's script are assembled in a temp directory at test time
instead, because a committed copy of the seed is exactly the drift this
framework exists to prevent.

Contracts shared with all gates: stdlib only; exit 0 = clean; failures print
as 'FAIL <subject>: <reason>'.

Usage: python3 run_gate_tests.py <repo-root>
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS_ROOT = ".agents/skills"
CHECK_SKILL = f"{SKILLS_ROOT}/dev-pattern/skill-format/scripts/check_skill.py"
CHECK_AGENTS = f"{SKILLS_ROOT}/dev-pattern/charter-format/scripts/check_agents_md.py"
LINT_MODULES = f"{SKILLS_ROOT}/dev-pattern/module-shape/scripts/verify_modules.py"
GEN_REGISTRY = f"{SKILLS_ROOT}/dev-procedure/generate-registry/scripts/generate_registry.py"
CHECK_CIF = f"{SKILLS_ROOT}/dev-pattern/citation-format/scripts/check_cif_references.py"
CHECK_GATES = f"{SKILLS_ROOT}/dev-pattern/skill-format/scripts/check_gates.py"
CHECK_BLUEPRINTS = f"{SKILLS_ROOT}/dev-pattern/blueprint-format/scripts/check_blueprint_format.py"
SEED = f"{SKILLS_ROOT}/dev-pattern/charter-format/assets/framework-charter.md.tmpl"

SKILL_FIXTURES = f"{SKILLS_ROOT}/dev-pattern/skill-format/assets/fixtures"
MODULE_FIXTURES = f"{SKILLS_ROOT}/dev-pattern/module-shape/assets/fixtures"
BLUEPRINT_FIXTURES = f"{SKILLS_ROOT}/dev-pattern/blueprint-format/assets/fixtures"
ENV_PATTERN = f"{SKILLS_ROOT}/dev-pattern/composition-root-shape"
CHECK_ENV = f"{ENV_PATTERN}/scripts/check_env_reads.py"
GOOD_BLUEPRINT = ("# Fixture blueprint\n\nStatus: active\n\nAssumes: nothing.\n")


def run(repo: Path, script: str, *args: str) -> tuple[int, str]:
    out = subprocess.run([sys.executable, str(repo / script), *args],
                         capture_output=True, text=True)
    return out.returncode, out.stdout + out.stderr


def expect(name: str, code: int, text: str, want_fail: bool, needle: str,
           results: list[str]) -> None:
    if want_fail and code == 0:
        results.append(f"FAIL gate-test {name}: gate passed a fixture that plants a violation - "
                       f"the check is not firing")
    elif not want_fail and code != 0:
        results.append(f"FAIL gate-test {name}: gate failed a clean fixture:\n{text.strip()}")
    elif needle and needle not in text:
        results.append(f"FAIL gate-test {name}: gate failed, but not for the expected reason "
                       f"(no {needle!r} in output):\n{text.strip()}")


def write(root: Path, rel: str, body: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")


def case_skills_gate(repo: Path, results: list[str]) -> None:
    with tempfile.TemporaryDirectory() as td:
        broken = Path(td) / "broken"
        shutil.copytree(repo / SKILL_FIXTURES / "broken", broken)
        for f in broken.rglob("SKILL.md.fixture"):
            f.rename(f.with_name("SKILL.md"))
        code, text = run(repo, CHECK_SKILL, str(broken))
    expect("check_skill/name-mismatch", code, text, True,
           "!= directory name", results)
    expect("check_skill/no-gates", code, text, True,
           "no gates - a skill must name", results)
    pattern = ("---\nname: p\ndescription: >\n  {desc}\nmetadata:\n  category: dev-pattern\n"
               "  version: \"1\"\n  gates: review\n{scope}---\n\n# P\n\n## When\nAlways.\n\n"
               "## The way\nLike this.\n\n{smells}## Related\nNone yet.\n\n## DONE means\n- no smells\n")
    good = dict(desc="How is it done? Use when doing it.", scope='  applies-to: "modules/**"\n',
                smells="## Smells\n- none\n\n")
    for name, override, needle in (
        ("pattern-clean", {}, ""),
        ("pattern-no-question", {"desc": "Use when doing it."}, "must open with the question"),
        ("pattern-no-scope", {"scope": ""}, "no metadata.applies-to"),
        ("pattern-no-smells", {"smells": ""}, "missing '## Smells' section"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "dev-pattern/p/SKILL.md", pattern.format(**{**good, **override}))
            code, text = run(repo, CHECK_SKILL, str(root))
            expect(f"check_skill/{name}", code, text, bool(needle), needle, results)
    procedure = ("---\nname: run-thing\ndescription: >\n  Use when running it.\nmetadata:\n"
                 "  category: dev-procedure\n  version: \"1\"\n  requires: \"{req}\"\n  gates: review\n"
                 "---\n\n# Run thing\n\n## When\n{line}\n\n## DONE means\n- done\n")
    for name, req, line, needle in (
        ("pattern-named-bare", "", "Follow p here.", "names pattern skill 'p'"),
        ("pattern-named-required", "p", "Follow p here.", ""),
        ("pattern-named-as-link", "", "Follow [p](../../dev-pattern/p) here.", ""),
        ("pattern-linked-elsewhere", "", "Follow p here.\n\nSee [the pattern](../../dev-pattern/p/).", ""),
        ("pattern-path-not-a-name", "", "Run `dev-pattern/p/scripts/x.py` and read p.md.", ""),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "dev-pattern/p/SKILL.md", pattern.format(**good))
            write(root, "dev-procedure/run-thing/SKILL.md", procedure.format(req=req, line=line))
            code, text = run(repo, CHECK_SKILL, str(root))
            expect(f"check_skill/{name}", code, text, bool(needle), needle, results)
            if name == "pattern-named-required":
                code, text = run(repo, CHECK_SKILL, str(root / "dev-procedure/run-thing"))
                expect("check_skill/one-skill-sees-its-neighbours", code, text, False, "", results)
    code, text = run(repo, CHECK_SKILL, str(repo / SKILLS_ROOT))
    expect("check_skill/real-tree-clean", code, text, False, "", results)


def case_module_gate(repo: Path, results: list[str]) -> None:
    code, text = run(repo, LINT_MODULES, str(repo / MODULE_FIXTURES / "illegal"))
    expect("verify_modules/sibling-import", code, text, True, "FAIL import-graph", results)
    expect("verify_modules/imported-assembler", code, text, True, "FAIL import-root", results)
    expect("verify_modules/sibling-via-from-import", code, text, True,
           "FAIL import-graph modules/m_other/from_form.py:1: imports m_agent from modules,",
           results)
    expect("verify_modules/import-of-loose-code", code, text, True,
           "FAIL import-loose modules/m_other/uses_shared.py", results)
    expect("verify_modules/loose-file", code, text, True, "FAIL loose-file modules/shared.py",
           results)
    expect("verify_modules/child-imports-parent-internal", code, text, True,
           "FAIL import-internal modules/m_agent/m_actions/peek.py", results)
    code, text = run(repo, LINT_MODULES, str(repo / MODULE_FIXTURES / "legal"))
    expect("verify_modules/legal-tree-clean", code, text, False, "", results)


def case_skill_module_imports(repo: Path, results: list[str]) -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/m_a/code.py", "from skills.dev.thing import helper\n")
        write(root, f"{SKILLS_ROOT}/dev-procedure/x/scripts/s.py", "import modules.m_a.code\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/skill-module-import", code, text, True, "FAIL skill-module-import",
               results)


def case_charter_gate(repo: Path, results: list[str]) -> None:
    """The verbatim framework block: assembled in temp so no copy of the seed
    is ever committed."""
    seed = (repo / SEED).read_text(encoding="utf-8")
    body = seed.split("-->", 1)[1].strip()
    part2 = ("\n## Part II — This project (fixture)\n\nProse.\n\n### What this repo is\n\nProse.\n"
             "\n### Repository layout\n\n- `modules/` - prose.\n"
             "\n### Root names\n\nnone\n"
             "\n### Enforcement gates (this project)\n\nProse.\n"
             "\n### Skills index (this project)\n\nProse.\n")
    marker_open = "<!-- adhd:framework-charter v3 | verbatim -->"
    marker_close = "<!-- /adhd:framework-charter -->"
    for name, block, want_fail, needle in (
            ("verbatim-ok", body, False, ""),
            ("verbatim-drift", body.replace("namespace-only grouping", "namespace grouping"), True,
             "framework block"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, SEED, seed)
            write(root, "AGENTS.md",
                  f"# fixture\n\n{marker_open}\n{block}\n{marker_close}\n{part2}")
            code, text = run(repo, CHECK_AGENTS, str(root))
            expect(f"check_agents_md/{name}", code, text, want_fail, needle, results)


def case_registry_gate(repo: Path, results: list[str]) -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / LINT_MODULES).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / LINT_MODULES, root / LINT_MODULES)
        write(root, "modules/m_a/keep.py", "x = 1\n")
        write(root, "blueprints/e/00-VISION.md", GOOD_BLUEPRINT)
        write(root, "REGISTRY.md", "# REGISTRY.md\n\n_generated: 2000-01-01 00:00_\n\nnonsense\n")
        code, text = run(repo, GEN_REGISTRY, str(root), "--check")
        expect("generate_registry/stale", code, text, True, "stale", results)
        run(repo, GEN_REGISTRY, str(root), "--write")
        code, text = run(repo, GEN_REGISTRY, str(root), "--check")
        expect("generate_registry/fresh", code, text, False, "", results)
        # The vacuity test: a projection that silently renders nothing is
        # indistinguishable from an empty repo, and REGISTRY.md lost whole
        # sections that way once - the freshness check stayed green because a
        # stale copy of nothing matches a fresh render of nothing.
        rendered = (root / "REGISTRY.md").read_text(encoding="utf-8")
        if "00-VISION.md" not in rendered:
            results.append("FAIL gate-test generate_registry/projects-blueprints: a blueprint exists and the "
                           "rendered registry has no row for it - the projection is dead, and freshness "
                           "alone cannot see that")
        if "m_a" not in rendered:
            results.append("FAIL gate-test generate_registry/projects-modules: a module exists and the "
                           "rendered registry has no row for it")


def case_reference_gate(repo: Path, results: list[str]) -> None:
    charter = ("# fixture charter\n\n### The module system\n\n"
               "1. A module knows no sibling exists.\n"
               "2. A module knows only its parent.\n\n"
               "### Storage and config (where things live)\n\n"
               "State lives under `project/state/<module_path>/`.\n")
    cases = (
        ("broken-link", "See [the missing thing](does-not-exist.md).\n", "FAIL link"),
        ("law-overcite", "Per module law 9 the tree is flat.\n", "FAIL law-cite"),
        ("drifted-quote", 'Module law 1 says "a module cannot see its siblings".\n',
         "FAIL charter-quote"),
        ("decision-cite", "Settled in decisions/D4 last week.\n", "FAIL decision-store"),
    )
    for name, body, needle in cases:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "AGENTS.md", charter)
            write(root, "blueprints/e/00-VISION.md", body)
            code, text = run(repo, CHECK_CIF, str(root))
            expect(f"check_cif_references/{name}", code, text, True, needle, results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", charter)
        write(root, "blueprints/e/00-VISION.md",
              'Module law 1 says "A module knows no sibling exists", so nothing leaks sideways.\n')
        code, text = run(repo, CHECK_CIF, str(root))
        expect("check_cif_references/charter-quote-ok", code, text, False, "", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", charter)
        write(root, "decisions/D0001-a-store-that-should-not-exist.md", "# D1 - why?\n")
        code, text = run(repo, CHECK_CIF, str(root))
        expect("check_cif_references/decision-store", code, text, True, "FAIL decision-store", results)


def case_root_gate(repo: Path, results: list[str]) -> None:
    """The repository root is a closed set of names. The file itself is never opened."""
    charter = (
        "# fixture\n\n## Part II — This project (fixture)\n\n"
        "### What this repo is\n\nProse.\n\n### Repository layout\n\nProse.\n\n"
        "### Root names\n\n{body}\n\n### Enforcement gates (this project)\n\nProse.\n\n"
        "### Skills index (this project)\n\nProse.\n"
    )
    table = (
        "| Path | Kind | Why it is at the root |\n"
        "|---|---|---|\n"
        "| index.html | entry | a browser opens this page |\n"
    )
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", charter.format(body="none"))
        write(root, "run_notes.sh", "echo hi\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/undeclared-root", code, text, True, "FAIL root run_notes.sh", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", charter.format(body=table))
        write(root, "index.html", "<!DOCTYPE html>\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/declared-entry", code, text, False, "", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", "# fixture\n\n## Part II\n\n### What this repo is\n\nProse.\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/missing-root-section", code, text, True,
               "FAIL root: Part II has no Root names section", results)


def case_blueprint_gate(repo: Path, results: list[str]) -> None:
    code, text = run(repo, CHECK_BLUEPRINTS, str(repo / BLUEPRINT_FIXTURES / "broken"))
    for name, needle in (("narrative-status", "is not one bare word"),
                         ("missing-status", "no 'Status:' line"),
                         ("missing-core-file", "FAIL core-file"),
                         ("missing-assumes", "FAIL assumes"),
                         ("off-table-marker", "not in the closed set"),
                         ("illegal-slot", "FAIL slot"),
                         ("long-paragraph", "over the 450-character mark"),
                         ("paragraph-run", "consecutive paragraphs"),
                         ("nothing-shown", "sections and nothing shown"),
                         ("wide-tree", "WARN tree-width"),
                         ("dead-diagram-path", "resolves to nothing on disk")):
        expect(f"check_blueprint_format/{name}", code, text, True, needle, results)
    code, text = run(repo, CHECK_BLUEPRINTS, str(repo))
    expect("check_blueprint_format/real-blueprints-clean", code, text, False, "", results)


def case_unrun_gate(repo: Path, results: list[str]) -> None:
    """A gate script that exists but that no suite invokes."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", "# fixture\n\n### The module system\n\n1. A law.\n")
        write(root, f"{SKILLS_ROOT}/dev-procedure/lonely/scripts/check_lonely.py", "print('hi')\n")
        write(root, f"{SKILLS_ROOT}/dev-procedure/lonely/SKILL.md",
              "---\nname: lonely\nmetadata:\n  gates: check_lonely\n---\n\n# Lonely\n")
        write(root, ".githooks/pre-commit", "#!/usr/bin/env bash\necho nothing\n")
        code, text = run(repo, CHECK_GATES, str(root))
        expect("check_gates/unrun-gate", code, text, True, "FAIL suite", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, f"{SKILLS_ROOT}/dev-pattern/ghost/SKILL.md",
              "---\nname: ghost\nmetadata:\n  gates: check_ghost\n---\n\n# Ghost\n")
        code, text = run(repo, CHECK_GATES, str(root))
        expect("check_gates/unresolved-gate", code, text, True, "FAIL gate", results)
    for name, line, want_fail in (
        ("gate-in-procedure", "python3 .agents/skills/dev-procedure/x/scripts/check_x.py . || fail=1", True),
        ("generator-check-in-procedure",
         "python3 .agents/skills/dev-procedure/x/scripts/gen_x.py . --check || fail=1", False),
        ("gate-in-pattern", "python3 .agents/skills/dev-pattern/x/scripts/check_x.py . || fail=1", False),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "AGENTS.md", "# fixture\n\n### The module system\n\n1. A law.\n")
            write(root, ".githooks/pre-commit", f"#!/usr/bin/env bash\n{line}\n")
            code, text = run(repo, CHECK_GATES, str(root))
            expect(f"check_gates/{name}", code, text, want_fail,
                   "FAIL gate-home" if want_fail else "", results)


def case_env_read_gate(repo: Path, results: list[str]) -> None:
    code, text = run(repo, CHECK_ENV, str(repo / ENV_PATTERN / "assets/fixtures/illegal"))
    expect("check_env_reads/getenv-outside-root", code, text, True,
           "FAIL env-read modules/m_a/internal/client.py:6: os.getenv", results)
    expect("check_env_reads/dotenv-outside-root", code, text, True,
           "FAIL env-read modules/m_a/internal/client.py:3: from dotenv", results)
    code, text = run(repo, CHECK_ENV, str(repo / ENV_PATTERN / "assets/fixtures/legal"))
    expect("check_env_reads/composition-root-allowed", code, text, False, "", results)
    code, text = run(repo, CHECK_ENV, str(repo))
    expect("check_env_reads/real-tree-clean", code, text, False, "", results)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    results: list[str] = []
    cases = (case_skills_gate, case_module_gate, case_skill_module_imports, case_charter_gate,
             case_registry_gate, case_reference_gate, case_root_gate, case_blueprint_gate,
             case_unrun_gate, case_env_read_gate)
    for fn in cases:
        fn(repo, results)
    for line in results:
        print(line)
    print(f"run_gate_tests: {len(cases)} case group(s), "
          f"{'CLEAN' if not results else f'{len(results)} failure(s)'}")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
