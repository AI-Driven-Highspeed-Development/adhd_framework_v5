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

import re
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
CHECK_CONFIG = f"{ENV_PATTERN}/scripts/check_config.py"
CHECK_IGNORE = f"{SKILLS_ROOT}/dev-pattern/gitignore-format/scripts/check_gitignore.py"
CHECK_EXCHANGE = f"{SKILLS_ROOT}/dev-pattern/module-exchange/scripts/check_exchange.py"
EXCHANGE_FIXTURES = f"{SKILLS_ROOT}/dev-pattern/module-exchange/assets/fixtures"
IGNORE_SEED = f"{SKILLS_ROOT}/dev-pattern/gitignore-format/assets/framework-block.gitignore"
GEN_IGNORE = f"{SKILLS_ROOT}/dev-procedure/generate-gitignore/scripts/generate_gitignore.py"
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
    for name, needle in (
            ("fourth-underscore-folder", "FAIL kind-place modules/_stuff:"),
            ("library-out-of-place", "FAIL kind-place modules/l_misplaced:"),
            ("binding-inside-operation", "FAIL kind-place modules/m_agent/b_inner:"),
            ("loose-file", "FAIL loose-file modules/shared.py"),
            ("charter-in-internal", "FAIL internal modules/m_agent/internal/AGENTS.md"),
            ("sibling-import", "FAIL import-graph modules/m_agent/m_actions/run.py"),
            ("child-imports-parent", "FAIL import-parent modules/m_agent/m_memory/store.py"),
            ("operation-imports-extension", "FAIL import-extension modules/m_agent/agent.py"),
            ("operation-imports-binding", "FAIL import-graph modules/m_other/thing.py"),
            ("sibling-via-from-import",
             "FAIL import-graph modules/m_other/from_form.py:1: imports m_agent from modules;"),
            ("import-of-loose-code", "FAIL import-loose modules/m_other/uses_shared.py"),
            ("child-imports-parent-internal", "FAIL import-internal modules/m_agent/m_actions/peek.py"),
            ("dynamic-import", "FAIL dynamic-import modules/m_other/loader.py"),
            ("extension-imports-stranger", "FAIL import-graph modules/m_agent/x_log/log.py"),
            ("library-imports-operation", "FAIL import-graph modules/_libraries/l_c/c.py"),
            ("imported-entry", "FAIL import-entry modules/b_hub/hub.py"),
            ("library-cycle", "FAIL import-cycle modules/_libraries/l_a"),
            ("binding-cycle", "FAIL import-cycle modules/b_hub"),
            ("contract-imports-package", "FAIL contract-import modules/_contracts/c_x/x.py"),
            ("contract-holds-function", "FAIL contract-content modules/_contracts/c_x/x.py"),
    ):
        expect(f"verify_modules/{name}", code, text, True, needle, results)
    code, text = run(repo, LINT_MODULES, str(repo / MODULE_FIXTURES / "legal"))
    expect("verify_modules/legal-tree-clean", code, text, False, "", results)
    if "WARN should-" in text:
        results.append(f"FAIL gate-test verify_modules/kept-warnings-silent: a warning the charter "
                       f"keeps was printed:\n{text.strip()}")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/m_a/a.py", "x = 1\n")
        write(root, "modules/b_one/one.py", "from modules.b_two.two import y\nfrom modules.m_a.a import x\n")
        write(root, "modules/b_two/two.py", "y = 1\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/warn-flatten-never-fails", code, text, False,
               "WARN should-flatten modules/b_one", results)
        expect("verify_modules/warn-become-parent", code, text, False,
               "WARN should-become-parent modules/b_one", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/_libraries/l_a/a.py", "x = 1\n")
        write(root, "project/playground/_libraries/l_a/try.py", "x = 1\n")
        write(root, "project/playground/_libraries/l_gone/try.py", "x = 1\n")
        code, text = run(repo, LINT_MODULES, str(root))
        expect("verify_modules/playground-mirrors-full-path", code, text, True,
               "FAIL project-mirror project/playground/_libraries/l_gone", results)
        if "project/playground/_libraries/l_a:" in text or "project/playground/_libraries/l_a " in text:
            results.append(f"FAIL gate-test verify_modules/playground-full-path-accepted: the folder "
                           f"mirroring an existing library was reported:\n{text.strip()}")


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
    for name, body, needle in (
        ("path-missing", "Excerpt from `modules/m_product/wire.py`:\n",
         "FAIL path .agents/skills/dev-pattern/p/SKILL.md:1"),
        ("path-exists", "Run `.agents/skills/dev-pattern/p/SKILL.md` by hand.\n", ""),
        ("path-pattern", "State lives in `project/state/<module_path>/` and `modules/m_x/*.py`.\n", ""),
        ("path-layout-dir", "Nothing under `project/config/` is ignored.\n", ""),
        ("path-in-fence", "```\nmodules/m_product/wire.py\n`modules/m_product/x.py`\n```\n", ""),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "AGENTS.md", charter)
            write(root, f"{SKILLS_ROOT}/dev-pattern/p/SKILL.md", body)
            code, text = run(repo, CHECK_CIF, str(root))
            expect(f"check_cif_references/{name}", code, text, bool(needle), needle, results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md", charter)
        write(root, "blueprints/e/00-VISION.md",
              'Module law 1 says "A module knows no sibling exists", so nothing leaks sideways.\n')
        code, text = run(repo, CHECK_CIF, str(root))
        expect("check_cif_references/charter-quote-ok", code, text, False, "", results)
    retired = charter.replace("2. A module knows only its parent.", "2. *Retired.* Replaced by law 1.")
    for name, rel, needle in (
        ("retired-law-in-skill", f"{SKILLS_ROOT}/dev-pattern/p/SKILL.md", "FAIL law-cite"),
        ("retired-law-in-blueprint", "blueprints/e/00-VISION.md", ""),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "AGENTS.md", retired)
            write(root, rel, "Module law 2 kept parents in view.\n")
            code, text = run(repo, CHECK_CIF, str(root))
            expect(f"check_cif_references/{name}", code, text, bool(needle), needle, results)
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


def case_project_gate(repo: Path, results: list[str]) -> None:
    """project/ is a closed set whose state/ and playground/ mirror module paths."""
    base = {"modules/m_a/code.py": "x = 1\n", "modules/m_a/m_b/code.py": "x = 1\n",
            "project/config/m_a.toml": "# fixture\n", "project/share/fonts/f.txt": "x\n",
            "project/state/m_a/m_b/db.txt": "x\n", "project/playground/m_a/output/o.txt": "x\n"}
    for name, extra, want_fail, needle in (
        ("clean", {}, False, ""),
        ("layout", {"project/scratch/x.txt": "x\n"}, True, "FAIL project-layout project/scratch"),
        ("playground-orphan", {"project/playground/m_gone/x.py": "x\n"}, True,
         "FAIL project-mirror project/playground/m_gone"),
        ("playground-child-orphan", {"project/playground/m_a/m_c/x.py": "x\n"}, True,
         "FAIL project-mirror project/playground/m_a/m_c"),
        ("playground-loose-file", {"project/playground/notes.md": "x\n"}, True,
         "FAIL project-mirror project/playground/notes.md"),
        ("state-orphan-warns", {"project/state/m_gone/db.txt": "x\n"}, False,
         "WARN project-mirror project/state/m_gone"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel, body in {**base, **extra}.items():
                write(root, rel, body)
            code, text = run(repo, LINT_MODULES, str(root))
            expect(f"verify_modules/project-{name}", code, text, want_fail, needle, results)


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
                         ("dead-diagram-path", "resolves to nothing on disk"),
                         ("no-required-files", "FAIL core-file blueprints/e3"),
                         ("notes-not-a-slot", "FAIL slot blueprints/e3/notes.md")):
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


def case_leftover_placeholders(repo: Path, results: list[str]) -> None:
    """A file made from a template with a placeholder still in it."""
    pattern = ("---\nname: p\ndescription: >\n  How is it done? Use when doing it.\nmetadata:\n"
               "  category: dev-pattern\n  version: \"1\"\n  gates: review\n  applies-to: \"x/**\"\n"
               "---\n\n# P\n\n## When\n{when}\n\n## The way\nLike this.\n\n## Smells\n- none\n\n"
               "## Related\nNone yet.\n\n## DONE means\n- no smells\n")
    for name, when, needle in (
        ("left-in", "__THE_SITUATION__", "template placeholder __THE_SITUATION__"),
        ("prose-left-in", "__The situation, concrete.__", "template placeholder __The situation"),
        ("inline-code-ok", "Fill every `__PLACEHOLDER__` in the copy.", ""),
        ("dunder-ok", "Python writes __pycache__ folders.", ""),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "dev-pattern/p/SKILL.md", pattern.format(when=when))
            code, text = run(repo, CHECK_SKILL, str(root))
            expect(f"check_skill/placeholder-{name}", code, text, bool(needle), needle, results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        tmpl = f"{SKILLS_ROOT}/dev-pattern/charter-format/assets/module.md.tmpl"
        write(root, "modules/m_a/AGENTS.md", (repo / tmpl).read_text(encoding="utf-8"))
        code, text = run(repo, CHECK_AGENTS, str(root))
        expect("check_agents_md/placeholder-left-in", code, text, True,
               "template placeholder __MODULE_NAME__", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        tmpl = f"{SKILLS_ROOT}/dev-pattern/blueprint-format/assets/templates"
        for name in ("00-VISION.md", "01-ARCHITECTURE.md", "90-STATUS.md"):
            write(root, f"blueprints/e/{name}", (repo / tmpl / f"{name}.tmpl").read_text(encoding="utf-8"))
        code, text = run(repo, CHECK_BLUEPRINTS, str(root))
        expect("check_blueprint_format/placeholder-left-in", code, text, True,
               "FAIL placeholder blueprints/e/00-VISION.md", results)


def case_suite_shape(repo: Path, results: list[str]) -> None:
    """The hook keeps going after a failure, CI runs the hook instead of
    listing gates, and suite scripts use only the standard library."""
    gate = f"{SKILLS_ROOT}/dev-pattern/x/scripts/check_x.py"
    line = f"python3 {gate} . || fail=1"
    doc = '"""check_x.py - the gate of the x pattern skill."""\n'
    for name, hook, workflow, script, needle in (
        ("clean", line, "run: bash .githooks/pre-commit\n", doc + "import json\n", ""),
        ("hook-line", f"python3 {gate} .", "", doc, "FAIL hook-line .githooks/pre-commit:2"),
        ("workflow-names-gate", line, f"run: python3 {gate} .\n", doc,
         "FAIL workflow .github/workflows/gates.yml:1"),
        ("non-stdlib-import", line, "", doc + "import yaml\n", f"FAIL stdlib {gate}:2: imports yaml"),
        ("sibling-import", line, "", doc + "import helper\n", ""),
        ("docstring-no-owner", line, "", '"""A checker."""\n', f"FAIL docstring {gate}"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, ".githooks/pre-commit", f"#!/usr/bin/env bash\n{hook}\n")
            write(root, gate, script)
            write(root, f"{SKILLS_ROOT}/dev-pattern/x/scripts/helper.py", "X = 1\n")
            if workflow:
                write(root, ".github/workflows/gates.yml", workflow)
            code, text = run(repo, CHECK_GATES, str(root))
            expect(f"check_gates/{name}", code, text, bool(needle), needle, results)


def case_gate_contract(repo: Path, results: list[str]) -> None:
    """Every script the suite runs prints its usage and exits 2 when called
    without its path argument."""
    suite = (repo / ".githooks/pre-commit").read_text(encoding="utf-8")
    for wf in sorted((repo / ".github/workflows").glob("*.y*ml")):
        suite += wf.read_text(encoding="utf-8")
    scripts = sorted(set(re.findall(r"\.agents/skills/\S+/scripts/\S+\.py", suite)))
    if not scripts:
        results.append("FAIL gate-test contract: found no suite scripts to test")
    for script in scripts:
        code, text = run(repo, script)
        if code != 2 or not text.strip():
            results.append(f"FAIL gate-test contract/{script}: with no argument it exited {code} "
                           f"and printed {len(text.strip())} character(s); a gate prints its "
                           f"docstring and exits 2")


def case_env_read_gate(repo: Path, results: list[str]) -> None:
    code, text = run(repo, CHECK_ENV, str(repo / ENV_PATTERN / "assets/fixtures/illegal"))
    expect("check_env_reads/getenv-outside-root", code, text, True,
           "FAIL env-read modules/m_a/internal/client.py:6: os.getenv", results)
    expect("check_env_reads/dotenv-outside-root", code, text, True,
           "FAIL env-read modules/m_a/internal/client.py:3: from dotenv", results)
    expect("check_env_reads/old-marker-not-an-entry", code, text, True,
           "FAIL env-read modules/m_a/wire.py:4: os.environ", results)
    expect("check_env_reads/aliased-os", code, text, True,
           "FAIL env-read modules/m_a/aliased.py:4: home.environ", results)
    code, text = run(repo, CHECK_ENV, str(repo / ENV_PATTERN / "assets/fixtures/legal"))
    expect("check_env_reads/entry-allowed", code, text, False, "", results)
    code, text = run(repo, CHECK_ENV, str(repo))
    expect("check_env_reads/real-tree-clean", code, text, False, "", results)


def case_config_gate(repo: Path, results: list[str]) -> None:
    root_py = ('import os\n_OVERRIDES = {"MODEL_NAME": "model_name"}\n\n'
               'def _secret(name):\n    return os.environ.get(name, "")\n\n'
               'KEY = _secret("API_KEY")\nDEBUG = "DEBUG" in os.environ\n')
    good_cfg = "# Config for m_a. No secrets.\n\n# Model name sent to the server.\nmodel_name = \"x\"\n"
    good_env = ("# Key for the model server.\nAPI_KEY=\n\n# Optional overrides.\n"
                "# MODEL_NAME=x\n# DEBUG=1\n")
    for name, cfg, env, needle in (
        ("clean", good_cfg, good_env, ""),
        ("no-header", "model_name = \"x\"\n", good_env, "FAIL config-header"),
        ("table", good_cfg + "\n# A table.\n[server]\nport = 1\n", good_env, "FAIL config-flat"),
        ("uncommented-key", good_cfg + "\nport = 1\n", good_env,
         "FAIL config-comment project/config/m_a.toml:6"),
        ("secret-key", good_cfg + "# The key.\napi_token = \"t\"\n", good_env, "FAIL config-secret"),
        ("bad-toml", "# Config.\nmodel_name = \n", good_env, "FAIL config-parse"),
        ("env-missing", good_cfg, "# Key for the model server.\nAPI_KEY=\n",
         "FAIL env-missing .env.example: modules/_entries/e_a.py reads DEBUG"),
        ("env-helper-read", good_cfg, "# Optional overrides.\n# MODEL_NAME=x\n# DEBUG=1\n",
         "reads API_KEY"),
        ("env-real-secret", good_cfg, good_env.replace("API_KEY=", "API_KEY=sk-live-123"),
         "FAIL env-secret .env.example:2"),
        ("env-uncommented", good_cfg, "API_KEY=\n# MODEL_NAME=x\n# DEBUG=1\n",
         "FAIL env-comment .env.example:1"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "modules/m_a/code.py", "x = 1\n")
            write(root, "modules/_entries/e_a.py", root_py)
            write(root, "project/config/m_a.toml", cfg)
            write(root, ".env.example", env)
            code, text = run(repo, CHECK_CONFIG, str(root))
            expect(f"check_config/{name}", code, text, bool(needle), needle, results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/m_a/code.py", "x = 1\n")
        write(root, "project/config/m_gone.toml", good_cfg)
        code, text = run(repo, CHECK_CONFIG, str(root))
        expect("check_config/orphan-config", code, text, True,
               "FAIL config-name project/config/m_gone.toml", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/_entries/e_a.py", "x = 1\n")
        write(root, "project/config/_entries/e_a.toml", good_cfg)
        write(root, "project/config/_entries/e_gone.toml", good_cfg)
        code, text = run(repo, CHECK_CONFIG, str(root))
        expect("check_config/orphan-entry-config", code, text, True,
               "FAIL config-name project/config/_entries/e_gone.toml", results)
        if "project/config/_entries/e_a.toml" in text:
            results.append(f"FAIL gate-test check_config/entry-config-accepted: the config of an "
                           f"existing entry was reported:\n{text.strip()}")
    code, text = run(repo, CHECK_CONFIG, str(repo))
    expect("check_config/real-repo-clean", code, text, False, "", results)


def git_repo(root: Path, seed: str, extra: str = "") -> None:
    """A temp git work tree whose root .gitignore is the seed block plus extra lines."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    write(root, IGNORE_SEED, seed)
    write(root, ".gitignore", seed + ("\n" + extra if extra else ""))


def case_gitignore_gate(repo: Path, results: list[str]) -> None:
    seed = (repo / IGNORE_SEED).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git_repo(root, seed)
        write(root, ".gitignore", ".env\n*.log\n")
        code, text = run(repo, GEN_IGNORE, str(root), "--check")
        expect("generate_gitignore/missing-block", code, text, True, "FAIL stale", results)
        code, text = run(repo, GEN_IGNORE, str(root), "--write")
        expect("generate_gitignore/drops-repeated-entry", code, text, False,
               "dropped '.env'", results)
        written = (root / ".gitignore").read_text(encoding="utf-8")
        if not written.startswith(seed) or "*.log" not in written:
            results.append("FAIL gate-test generate_gitignore/write: the block is not at the top, "
                           "or a project entry was lost")
        code, text = run(repo, GEN_IGNORE, str(root), "--check")
        expect("generate_gitignore/fresh", code, text, False, "", results)
        write(root, ".gitignore", written + "# <<< adhd:gitignore\n")
        code, text = run(repo, GEN_IGNORE, str(root), "--write")
        expect("generate_gitignore/broken-markers", code, text, True, "FAIL markers", results)
    for name, extra, files, needle in (
        ("clean", "*.log\n", {"project/share/models/.gitignore": "*\n!.gitignore\n",
                              "modules/m_a/.gitignore": "build/\n",
                              "project/playground/m_a/.gitignore": "output/\n"}, ""),
        ("unignored-secret", "!.env\n", {}, "FAIL required .env"),
        ("config-ignored", "project/config/\n", {}, "FAIL config-ignored project/config/"),
        ("root-rule", "modules/m_a/build/\n", {}, "FAIL root-rule .gitignore:7"),
        ("placement", "", {"blueprints/.gitignore": "x\n"}, "FAIL placement blueprints/.gitignore"),
        ("escape", "", {"modules/m_a/.gitignore": "../m_b/cache/\n"},
         "FAIL escape modules/m_a/.gitignore:1"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            git_repo(root, seed, extra)
            for rel, body in files.items():
                write(root, rel, body)
            code, text = run(repo, CHECK_IGNORE, str(root))
            expect(f"check_gitignore/{name}", code, text, bool(needle), needle, results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git_repo(root, seed)
        write(root, "notes.log", "x\n")
        subprocess.run(["git", "-C", str(root), "add", "notes.log"], check=True)
        write(root, ".gitignore", seed + "\n*.log\n")
        code, text = run(repo, CHECK_IGNORE, str(root))
        expect("check_gitignore/tracked-ignored", code, text, True,
               "FAIL tracked-ignored notes.log", results)
    code, text = run(repo, CHECK_IGNORE, str(repo))
    expect("check_gitignore/real-repo-clean", code, text, False, "", results)


def case_exchange_gate(repo: Path, results: list[str]) -> None:
    code, text = run(repo, CHECK_EXCHANGE, str(repo / EXCHANGE_FIXTURES / "broken"))
    for name, needle in (("lock-stamp", "FAIL lock-stamp"),
                         ("lock-missing", "FAIL lock-missing"),
                         ("lock-hash", "FAIL lock-hash"),
                         ("lock-key", "FAIL lock-key"),
                         ("lock-wire", "FAIL lock-wire"),
                         ("list-path", "FAIL list-path"),
                         ("list-name", "FAIL list-name"),
                         ("list-version", "FAIL list-version")):
        expect(f"check_exchange/{name}", code, text, True, needle, results)
    code, text = run(repo, CHECK_EXCHANGE, str(repo / EXCHANGE_FIXTURES / "legal"))
    expect("check_exchange/clean-fixture", code, text, False, "", results)
    code, text = run(repo, CHECK_EXCHANGE, str(repo))
    expect("check_exchange/real-repo-clean", code, text, False, "", results)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    results: list[str] = []
    cases = (case_skills_gate, case_module_gate, case_skill_module_imports, case_charter_gate,
             case_registry_gate, case_reference_gate, case_root_gate, case_project_gate,
             case_blueprint_gate,
             case_unrun_gate, case_suite_shape, case_gate_contract, case_leftover_placeholders,
             case_env_read_gate,
             case_config_gate, case_gitignore_gate, case_exchange_gate)
    for fn in cases:
        fn(repo, results)
    for line in results:
        print(line)
    print(f"run_gate_tests: {len(cases)} case group(s), "
          f"{'CLEAN' if not results else f'{len(results)} failure(s)'}")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
