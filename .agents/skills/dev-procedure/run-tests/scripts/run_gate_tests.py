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

import os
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
CHECK_TASK_FILE = f"{SKILLS_ROOT}/ops-pattern/task-file-format/scripts/check_task_file.py"
TASK_FIXTURES = f"{SKILLS_ROOT}/ops-pattern/task-file-format/assets/fixtures"
CHECK_WORKER_FILE = f"{SKILLS_ROOT}/ops-pattern/worker-file-format/scripts/check_worker_file.py"
WORKER_FIXTURES = f"{SKILLS_ROOT}/ops-pattern/worker-file-format/assets/fixtures"
CHECK_MODELS = f"{SKILLS_ROOT}/ops-pattern/models-format/scripts/check_models.py"
MODELS_FIXTURES = f"{SKILLS_ROOT}/ops-pattern/models-format/assets/fixtures"
FRAMEWORK_SET = f"{SKILLS_ROOT}/dev-procedure/author-agents-md/scripts/framework_set.py"
LAND_MODULE = f"{SKILLS_ROOT}/dev-procedure/create-module/scripts/land_module.py"
CHECK_TOOL_LISTS = f"{SKILLS_ROOT}/domain-pattern/tool-lists/scripts/check_tool_lists.py"
CHECK_METHOD_LIST = f"{SKILLS_ROOT}/domain-pattern/method-list/scripts/check_method_list.py"
CHECK_A2UI_OFFER = f"{SKILLS_ROOT}/domain-pattern/a2ui-offer/scripts/check_a2ui_offer.py"
OFFER_FIXTURES = f"{SKILLS_ROOT}/domain-pattern/a2ui-offer/assets/fixtures"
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
    for name, cat, mod, needle in (
        ("module-ops-ok", "ops-procedure", "modules/m_agent_worker", ""),
        ("module-entry-ok", "ops-procedure", "modules/_entries/e_agent_worker.py", ""),
        ("module-dev-forbidden", "dev-procedure", "modules/m_agent_worker", "metadata.module is forbidden"),
        ("module-bad-path", "ops-procedure", "not_a_module", "is not a module path"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, f"{cat}/run-thing/SKILL.md",
                  f"---\nname: run-thing\ndescription: >\n  Use when running it.\nmetadata:\n"
                  f"  category: {cat}\n  version: \"1\"\n  module: \"{mod}\"\n  gates: review\n"
                  f"---\n\n# Run thing\n\n## When\nAlways.\n\n## DONE means\n- done\n")
            code, text = run(repo, CHECK_SKILL, str(root))
            expect(f"check_skill/{name}", code, text, bool(needle), needle, results)
    for name, cat, hooks, is_pat, needle in (
        ("hooks-ops-ok", "ops-procedure", "before-work, implement, after-work", False, ""),
        ("hooks-domain-ok", "domain-procedure", "after-work", False, ""),
        ("hooks-dev-forbidden", "dev-procedure", "before-work", False, "metadata.hooks is allowed only"),
        ("hooks-pattern-forbidden", "ops-pattern", "before-work", True, "metadata.hooks is allowed only"),
        ("hooks-unknown", "ops-procedure", "before-work, deploy", False, "unknown metadata.hooks stage"),
        ("hooks-duplicate", "ops-procedure", "before-work, before-work", False, "duplicate metadata.hooks stage"),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            if is_pat:
                write(root, f"{cat}/my-pat/SKILL.md",
                      f"---\nname: my-pat\ndescription: >\n  What shape? Use when editing.\nmetadata:\n"
                      f"  category: {cat}\n  version: \"1\"\n  hooks: \"{hooks}\"\n"
                      f"  applies-to: \"x/**\"\n  gates: review\n---\n\n# My pat\n\n## When\nA.\n\n"
                      f"## The way\nB.\n\n## Smells\nC.\n\n## Related\nD.\n\n## DONE means\n- ok\n")
            else:
                write(root, f"{cat}/run-thing/SKILL.md",
                      f"---\nname: run-thing\ndescription: >\n  Use when running it.\nmetadata:\n"
                      f"  category: {cat}\n  version: \"1\"\n  hooks: \"{hooks}\"\n  gates: review\n"
                      f"---\n\n# Run thing\n\n## When\nAlways.\n\n## DONE means\n- done\n")
            code, text = run(repo, CHECK_SKILL, str(root))
            expect(f"check_skill/{name}", code, text, bool(needle), needle, results)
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
    # Language-neutral stubs/ subfolder: allowed while active, rejects other subdirs or loose code, warns when built.
    def make_bp(root: Path, status: str) -> None:
        body = (f"# Demo\n\nStatus: {status}\n\nAssumes: nothing beyond the root charter\n\n"
                "## 🎯 Goal\n\n**Demo lead.**\n")
        for name in ("00-VISION.md", "01-ARCHITECTURE.md", "90-STATUS.md"):
            write(root, f"blueprints/demo/{name}", body)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_bp(root, "active")
        write(root, "blueprints/demo/stubs/store.py", "class Store:\n    pass\n")
        write(root, "blueprints/demo/stubs/api.ts", "export interface Api {}\n")
        code, text = run(repo, CHECK_BLUEPRINTS, str(root))
        expect("check_blueprint_format/stubs-active-ok", code, text, False, "", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_bp(root, "active")
        write(root, "blueprints/demo/extra/foo.py", "x = 1\n")
        code, text = run(repo, CHECK_BLUEPRINTS, str(root))
        expect("check_blueprint_format/illegal-subdir", code, text, True, "FAIL slot blueprints/demo/extra", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_bp(root, "active")
        write(root, "blueprints/demo/loose.py", "x = 1\n")
        code, text = run(repo, CHECK_BLUEPRINTS, str(root))
        expect("check_blueprint_format/loose-code-at-root", code, text, True, "FAIL slot blueprints/demo/loose.py", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_bp(root, "built")
        write(root, "blueprints/demo/stubs/store.py", "class Store:\n    pass\n")
        code, text = run(repo, CHECK_BLUEPRINTS, str(root))
        expect("check_blueprint_format/stubs-built-warns", code, text, False, "WARN stubs blueprints/demo/stubs", results)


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
    for name, rel_script, line, want_fail in (
        ("gate-in-procedure", f"{SKILLS_ROOT}/dev-procedure/x/scripts/check_x.py",
         "python3 .agents/skills/dev-procedure/x/scripts/check_x.py . || fail=1", True),
        ("generator-check-in-procedure", f"{SKILLS_ROOT}/dev-procedure/x/scripts/gen_x.py",
         "python3 .agents/skills/dev-procedure/x/scripts/gen_x.py . --check || fail=1", False),
        ("gate-in-pattern", f"{SKILLS_ROOT}/dev-pattern/x/scripts/check_x.py",
         "python3 .agents/skills/dev-pattern/x/scripts/check_x.py . || fail=1", False),
    ):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            write(root, "AGENTS.md", "# fixture\n\n### The module system\n\n1. A law.\n")
            write(root, rel_script, '"""check - the gate of the x pattern skill."""\n')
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
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, ".githooks/pre-commit",
              "#!/usr/bin/env bash\npython3 .agents/skills/ops-pattern/ghost/scripts/check_ghost.py . || fail=1\n")
        code, text = run(repo, CHECK_GATES, str(root))
        expect("check_gates/hook-missing", code, text, True, "FAIL hook-missing", results)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, f"{SKILLS_ROOT}/ops-procedure/run-x/SKILL.md",
              "---\nname: run-x\nmetadata:\n  category: ops-procedure\n  module: modules/m_gone\n  gates: review\n---\n")
        code, text = run(repo, CHECK_GATES, str(root))
        expect("check_gates/orphan-skill", code, text, True, "FAIL orphan-skill", results)
        write(root, "modules/m_gone/AGENTS.md", "# m_gone\n")
        code, text = run(repo, CHECK_GATES, str(root))
        expect("check_gates/bound-module-present", code, text, False, "", results)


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


def case_product_files_gate(repo: Path, results: list[str]) -> None:
    # These cases exercise the product files of a repository that holds three gates of its own. A repository
    # without them, the seed among them, has nothing for them to run on, and the line says so.
    if not all((repo / gate).is_file() for gate in (CHECK_TOOL_LISTS, CHECK_METHOD_LIST, CHECK_A2UI_OFFER)):
        print("run_gate_tests: the cases of product files are not run here, because this repository holds "
              "none of the three gates they exercise")
        return
    code, text = run(repo, CHECK_TOOL_LISTS, str(repo))
    expect("tool-lists/repo", code, text, False, "", results)
    code, text = run(repo, CHECK_METHOD_LIST, str(repo))
    expect("method-list/repo", code, text, False, "", results)
    code, text = run(repo, CHECK_A2UI_OFFER, str(repo))
    expect("a2ui-offer/repo", code, text, False, "", results)
    good_tools = "def tool_lists(product):\n    return {'read': [], 'draft': [], 'write': [], 'destructive': []}\n"
    bad_tools = "def tool_lists(product):\n    return {'read': [], 'write': []}\n"
    good_offer = ("def a2ui_offer(product):\n"
                  "    return {'about': 'Items.', 'windows': {}, 'surfaces': None, "
                  "'components': None, 'behaviored_components': {}}\n")
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "modules/m_demo/tool_lists.py", good_tools)
        write(root, "modules/m_demo/a2ui_offer.py", good_offer)
        code, text = run(repo, CHECK_TOOL_LISTS, str(root))
        expect("tool-lists/clean", code, text, False, "", results)
        code, text = run(repo, CHECK_A2UI_OFFER, str(root))
        expect("a2ui-offer/clean", code, text, False, "", results)
        code, text = run(repo, CHECK_A2UI_OFFER, f"{OFFER_FIXTURES}/legal")
        expect("a2ui-offer/child-method", code, text, False, "", results)
        code, text = run(repo, CHECK_A2UI_OFFER, f"{OFFER_FIXTURES}/illegal")
        expect("a2ui-offer/stranger-method", code, text, True, "no child operation", results)
        write(root, "modules/m_demo/other.py", "from .a2ui_offer import a2ui_offer\n")
        code, text = run(repo, CHECK_A2UI_OFFER, str(root))
        expect("a2ui-offer/import", code, text, True, "does not import", results)
        write(root, "modules/m_demo/other.py", "x = 1\n")
        write(root, "modules/m_demo/toys.py", "from .a2ui_offer import a2ui_offer\n")
        code, text = run(repo, CHECK_A2UI_OFFER, str(root))
        expect("a2ui-offer/toys-import", code, text, False, "", results)
        write(root, "modules/m_demo/tool_lists.py", bad_tools)
        code, text = run(repo, CHECK_TOOL_LISTS, str(root))
        expect("tool-lists/keys", code, text, True, "FAIL tool-lists", results)
        write(root, "modules/m_demo/use.py", "from tool_lists import tool_lists\n")
        write(root, "modules/m_demo/tool_lists.py", good_tools)
        code, text = run(repo, CHECK_TOOL_LISTS, str(root))
        expect("tool-lists/import", code, text, True, "does not import", results)
        with tempfile.TemporaryDirectory() as td2:
            ml_root = Path(td2)
            good_methods = ('def methods(product):\n'
                            '    return [\n'
                            '        {"method": product.read, "danger": "read"},\n'
                            '        {"method": product.add, "danger": "write", "leaks": ["internet"]},\n'
                            '    ]\n')
            write(ml_root, "modules/m_demo/methods.py", good_methods)
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/clean", code, text, False, "", results)
            write(ml_root, "modules/m_demo/methods.py",
                  'def methods(product):\n'
                  '    return [{"method": product.read, "danger": "delete"}]\n')
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/danger", code, text, True, "danger", results)
            write(ml_root, "modules/m_demo/methods.py",
                  'def methods(product):\n'
                  '    return [{"method": product.read, "danger": "read", "leaks": ["sends"]}]\n')
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/leaks", code, text, True, "leaks", results)
            # The answers tag: "file" is a method that answers a file's bytes; any other word is refused.
            write(ml_root, "modules/m_demo/methods.py",
                  'def methods(product):\n'
                  '    return [{"method": product.file, "danger": "read", "answers": "file"}]\n')
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/answers-clean", code, text, False, "", results)
            write(ml_root, "modules/m_demo/methods.py",
                  'def methods(product):\n'
                  '    return [{"method": product.file, "danger": "read", "answers": "page"}]\n')
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/answers", code, text, True, "answers", results)
            write(ml_root, "modules/m_demo/methods.py",
                  'def methods(product):\n'
                  '    return [\n'
                  '        {"method": product.read, "danger": "read"},\n'
                  '        {"method": product.read, "danger": "write"},\n'
                  '    ]\n')
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/twice", code, text, True, "listed twice", results)
            write(ml_root, "modules/m_demo/use.py", "from methods import methods\n")
            code, text = run(repo, CHECK_METHOD_LIST, str(ml_root))
            expect("method-list/import", code, text, True, "does not import", results)
        write(root, "modules/m_demo/a2ui_offer.py", "def a2ui_offer(product):\n    return {'about': 'x'}\n")
        code, text = run(repo, CHECK_A2UI_OFFER, str(root))
        expect("a2ui-offer/keys", code, text, True, "FAIL a2ui-offer", results)
        write(root, "modules/m_demo/a2ui_offer.py",
              "def a2ui_offer(product):\n    return {'about': 'x', 'presets': {}}\n")
        code, text = run(repo, CHECK_A2UI_OFFER, str(root))
        expect("a2ui-offer/old-key", code, text, True, "FAIL a2ui-offer", results)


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


def _each_fault(repo: Path, gate: str, tree: Path, prefix: str, results: list[str], flag: str = "") -> None:
    """Every folder under an illegal fixture tree is named for the one label it plants: the gate must fail
    there, for that label and for no other. A fixture that trips a second label tests two rules at once.
    `flag` is the argument a gate takes before the folder when its fixtures are of another kind."""
    for folder in sorted(tree.iterdir()):
        if not folder.is_dir():
            continue
        code, text = run(repo, gate, *((flag, str(folder)) if flag else (str(folder),)))
        labels = sorted({line.split()[1] for line in text.splitlines() if line.startswith("FAIL ")})
        if code != 1 or labels != [folder.name]:
            results.append(f"FAIL gate-test {prefix}/{folder.name}: exit {code}, labels {labels}; a fixture "
                           "named for a label must fail for that label alone")


def case_task_file_gate(repo: Path, results: list[str]) -> None:
    """The task file gate: the legal fixture passes, each illegal folder fails on exactly its own label,
    the type folders it ships with are clean, and the repository is clean."""
    if not (repo / CHECK_TASK_FILE).is_file():
        print("run_gate_tests: task-file-format cases skipped here (skill not installed)")
        return
    code, text = run(repo, CHECK_TASK_FILE, str(repo / TASK_FIXTURES / "legal"))
    expect("check_task_file/clean-fixture", code, text, False, "", results)
    _each_fault(repo, CHECK_TASK_FILE, repo / TASK_FIXTURES / "illegal", "check_task_file", results)
    # The type folders themselves: the shipped ones are clean, and each illegal one is a copy of the
    # code-edit folder with one fault, checked in the mode that reads type folders.
    code, text = run(repo, CHECK_TASK_FILE, "--types")
    expect("check_task_file/types-clean", code, text, False, "", results)
    _each_fault(repo, CHECK_TASK_FILE, repo / TASK_FIXTURES / "types-illegal", "check_task_file/types",
                results, "--types")
    code, text = run(repo, CHECK_TASK_FILE, str(repo))
    expect("check_task_file/real-repo-clean", code, text, False, "", results)


# A record as the entry writes it: the base file names the worker, the endpoint and the call; a living
# type file names the type and carries its model, last run, probe, clean runs, and evidence config tags.
A_BASE = ("# Worker: {name}\nEndpoint: qwen-coder\n"
          "Called: the entry modules/_entries/e_agent_worker.py, run with --worker {name}, --type-dir <type "
          "folder> and a task file\n\n## Route facts\n- none recorded.\n")
A_TYPE = ("# {type}\nModel: Qwen3-Coder-480B\n{last_run}\n{probed}\n{clean_runs}\n\n"
          "## Ready\n- {ready}\n\n"
          "## Trusted to report\n- none yet.\n\n## Pairs\n- none yet.\n")


def case_worker_file_gate(repo: Path, results: list[str]) -> None:
    """The gate is pointed at a machine folder - the folder that holds `models.toml` and the `workers`
    folder - so each fixture is one machine folder holding one worker folder with one planted fault."""
    if not (repo / CHECK_WORKER_FILE).is_file():
        print("run_gate_tests: worker-file-format cases skipped here (skill not installed)")
        return
    code, text = run(repo, CHECK_WORKER_FILE, str(repo / WORKER_FIXTURES / "legal"))
    expect("check_worker_file/clean-fixture", code, text, False, "", results)
    _each_fault(repo, CHECK_WORKER_FILE, repo / WORKER_FIXTURES / "illegal", "check_worker_file", results)
    code, text = run(repo, CHECK_WORKER_FILE, "--enums")
    expect("check_worker_file/enums", code, text, False, "Counter: ", results)
    # Assembled in temp, so no home folder is written to. 1. A record as the first dispatch leaves it:
    # a base file, and a living type file no run has tried.
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "models.toml",
              '[qwen-coder]\nmodel_name = "Qwen3-Coder-480B"\ncontext_tokens = 262144\n'
              'thinking = true\ncost = "free"\n')
        worker = root / "workers" / "qwen-3-coder"
        write(worker, "WORKER.md", A_BASE.format(name="qwen-3-coder"))
        write(worker, "code-edit.md",
              A_TYPE.format(type="code-edit", last_run="Last run: none", probed="Probed: not yet",
                            clean_runs="Clean runs: 0 (config none)", ready="untested"))
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/fresh-dispatch-opens", code, text, False, "", results)
        # 2. One record file on its own is read by its name.
        code, text = run(repo, CHECK_WORKER_FILE, str(worker / "WORKER.md"))
        expect("check_worker_file/one-base-file", code, text, False, "", results)
        # 3. A section the type file does not hold, and a section with nothing under it: the same two
        #    labels the base file carries.
        record = worker / "code-edit.md"
        record.write_text(record.read_text() + "\n## Route facts\n- a fact.\n")
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/type-section-name", code, text, True, "FAIL section-name", results)
        record.write_text(A_TYPE.format(type="code-edit", last_run="Last run: none", probed="Probed: not yet",
                                        clean_runs="Clean runs: 0 (config none)",
                                        ready="untested").replace("## Trusted to report\n- none yet.\n",
                                                                  "## Trusted to report\n"))
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/type-section-silent", code, text, True, "FAIL section-silent", results)
        write(worker, "code-edit.md",
              A_TYPE.format(type="code-edit", last_run="Last run: none", probed="Probed: not yet",
                            clean_runs="Clean runs: 0 (config none)", ready="untested"))
        # 4. The machine folder holds no `models.toml`: the endpoint names are the models gate's to
        #    check, so the records are checked for shape and the gate says in a WARN line that it
        #    skipped the names.
        (root / "models.toml").unlink()
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/no-models-file-warns", code, text, False, "WARN endpoint-tables-missing",
               results)


def case_models_gate(repo: Path, results: list[str]) -> None:
    """The models gate reads the machine folder: models.toml, and models.local.toml
    when it is there. A machine with no such folder is a machine with no endpoints,
    which is a fact to report, not a violation - so it warns and exits 0."""
    if not (repo / CHECK_MODELS).is_file():
        print("run_gate_tests: models-format cases skipped here (skill not installed)")
        return
    code, text = run(repo, CHECK_MODELS, str(repo / MODELS_FIXTURES / "legal"))
    expect("check_models/clean-fixture", code, text, False, "", results)
    for name in ("models-missing", "models-parse", "endpoint-name", "key-missing",
                 "key-unknown", "value-type", "local-orphan", "local-empty"):
        code, text = run(repo, CHECK_MODELS, str(repo / MODELS_FIXTURES / "illegal" / name))
        expect(f"check_models/{name}", code, text, True, f"FAIL {name}", results)
    with tempfile.TemporaryDirectory() as td:
        absent = Path(td) / "no-machine-folder"
        code, text = run(repo, CHECK_MODELS, str(absent))
    expect("check_models/machine-folder-missing", code, text, False,
           "WARN machine-folder-missing", results)


def case_framework_set_gate(repo: Path, results: list[str]) -> None:
    """The framework set: the marker's hash equals the hash of the files on disk."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "AGENTS.md",
              "# fixture\n\n<!-- adhd:framework-charter v1 | verbatim framework block (Part I) -->\n"
              "Framework block text.\n<!-- /adhd:framework-charter -->\n\n## Part II\n\nProse.\n")
        write(root, SEED,
              "<!--\nVersion: v1.\n-->\n\nTemplate block text.\n")
        write(root, f"{SKILLS_ROOT}/dev-procedure/author-agents-md/SKILL.md", "# procedure\n")
        write(root, f"{SKILLS_ROOT}/dev-pattern/charter-format/SKILL.md", "# pattern\n")
        write(root, ".githooks/pre-commit", "#!/usr/bin/env bash\necho gates\n")
        write(root, ".github/workflows/gates.yml", "name: gates\n")
        # 1. --write sets the marker's hash and raises the stamp by one.
        code, text = run(repo, FRAMEWORK_SET, str(root), "--write")
        expect("framework_set/write-exits-0", code, text, False, "", results)
        # 2. --check is clean after --write.
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/check-clean", code, text, False, "", results)
        # 3. --write raised the stamp: v1 -> v2.
        if "adhd:framework-charter v2 " not in (root / "AGENTS.md").read_text(encoding="utf-8"):
            results.append("FAIL gate-test framework_set/stamp-raised: after --write on a changed set "
                           "the marker's stamp is not v2")
        # 4. Changing one file of the set makes --check fail with set-mismatch.
        write(root, f"{SKILLS_ROOT}/dev-pattern/charter-format/SKILL.md", "# pattern changed\n")
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/set-mismatch", code, text, True, "FAIL set-mismatch", results)
        # 5. --write + --check is clean and the stamp reads v3.
        code, text = run(repo, FRAMEWORK_SET, str(root), "--write")
        expect("framework_set/rewrite-exits-0", code, text, False, "", results)
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/rewrite-check-clean", code, text, False, "", results)
        # 6. A marker whose hash is replaced by 64 zeros fails with set-mismatch.
        agents_text = (root / "AGENTS.md").read_text(encoding="utf-8")
        broken = re.sub(r"set = sha256:[0-9a-f]{64}",
                        "set = sha256:" + "0" * 64, agents_text, count=1)
        (root / "AGENTS.md").write_text(broken, encoding="utf-8")
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/set-mismatch-zeroed-hash", code, text, True, "FAIL set-mismatch",
               results)
        # 7. A marker with its set = ... part removed fails with set-missing.
        agents_text2 = (root / "AGENTS.md").read_text(encoding="utf-8")
        stripped = re.sub(r" \| set = sha256:[0-9a-f]{64}", "", agents_text2, count=1)
        (root / "AGENTS.md").write_text(stripped, encoding="utf-8")
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/set-missing-no-hash", code, text, True, "FAIL set-missing", results)
        # 8. The tool writes the hash back; a template whose Version is then changed to v9 fails
        #    with stamp-mismatch.
        code, text = run(repo, FRAMEWORK_SET, str(root), "--write")
        expect("framework_set/restore-exits-0", code, text, False, "", results)
        seed_text = (root / SEED).read_text(encoding="utf-8")
        (root / SEED).write_text(re.sub(r"Version: v\d+\.", "Version: v9.", seed_text, count=1),
                                 encoding="utf-8")
        code, text = run(repo, FRAMEWORK_SET, str(root), "--check")
        expect("framework_set/stamp-mismatch-v9", code, text, True, "FAIL stamp-mismatch", results)
        # 9. Called with no path argument: prints its docstring and exits 2.
        code, text = run(repo, FRAMEWORK_SET)
        if code != 2 or not text.strip():
            results.append(f"FAIL gate-test framework_set/no-args-usage: with no argument it exited {code} "
                           f"and printed {len(text.strip())} character(s); a gate prints its "
                           f"docstring and exits 2")

def case_land_module_gate(repo: Path, results: list[str]) -> None:
    """A landing: the subtree and its bound skills arrive, the entry pins them, and a hand edit fails the check."""
    with tempfile.TemporaryDirectory() as source_td, tempfile.TemporaryDirectory() as target_td:
        source, target = Path(source_td), Path(target_td)
        subprocess.run(["git", "init", "-q", str(source)], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "--allow-empty", "-m", "init"], check=True)
        write(source, "modules/_libraries/l_tool/AGENTS.md", "# l_tool\n\n## Purpose\nA tool.\n")
        write(source, "modules/_libraries/l_tool/tool.py", "VALUE = 1\n")
        write(source, "modules/m_thing/AGENTS.md", "# m_thing\n\n## Purpose\nA thing.\n")
        write(source, f"{SKILLS_ROOT}/domain-pattern/tool-shape/SKILL.md",
              "---\nname: tool-shape\nmetadata:\n  category: domain-pattern\n  version: \"1\"\n"
              "  requires: \"\"\n  gates: \"review\"\n  applies-to: \"**/tool.py\"\n---\n\n# Tool shape\n")
        subprocess.run(["git", "-C", str(source), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "-m", "source"], check=True)
        write(target, "AGENTS.md", "# target\n\n<!-- adhd:framework-charter v40 | verbatim framework block -->\n"
              "Block.\n<!-- /adhd:framework-charter -->\n")
        write(target, ".githooks/pre-commit", "#!/usr/bin/env bash\npython3 other.py . || fail=1\n")
        # 1. pin names the hash and the one skill bound to the subtree.
        code, text = run(repo, LAND_MODULE, str(source), "pin", "modules/_libraries/l_tool")
        expect("land_module/pin", code, text, False, "'.agents/skills/domain-pattern/tool-shape'", results)
        # 2. A wire the target does not hold refuses the landing, and nothing is written.
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/m_thing",
                         "--wire", "modules/_libraries/l_absent")
        expect("land_module/wire-refused", code, text, True, "REFUSED", results)
        if (target / "adhd.lock").exists():
            results.append("FAIL gate-test land_module/wire-refused-wrote: a refused landing wrote adhd.lock")
        # 3. The landing copies the subtree and its bound skill, writes the entry and keeps the hook as it was.
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_tool")
        expect("land_module/land", code, text, False, "landed modules/_libraries/l_tool and 1 skill(s)", results)
        if not (target / ".agents/skills/domain-pattern/tool-shape/SKILL.md").is_file():
            results.append("FAIL gate-test land_module/skill-landed: the bound skill did not land with the subtree")
        # 4. The check is clean, and a landed file edited by hand fails it.
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("land_module/check-clean", code, text, False, "", results)
        write(target, "modules/_libraries/l_tool/tool.py", "VALUE = 2\n")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("land_module/lock-content", code, text, True, "FAIL lock-content", results)
        # 5. An update of an edited copy is refused; of a restored copy it lands again.
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_tool",
                         "--update")
        expect("land_module/update-refused", code, text, True, "REFUSED", results)
        write(target, "modules/_libraries/l_tool/tool.py", "VALUE = 1\n")
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_tool")
        expect("land_module/exists-refused", code, text, True, "already exists", results)
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_tool",
                         "--update")
        expect("land_module/update", code, text, False, "", results)
        # 6. A listed skill removed from the tree fails the check.
        shutil.rmtree(target / ".agents/skills/domain-pattern/tool-shape")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("land_module/lock-skill", code, text, True, "FAIL lock-skill ", results)
        # 7. An entry that names a publisher key does not land.
        lock_text = (target / "adhd.lock").read_text(encoding="utf-8")
        (target / "adhd.lock").write_text(lock_text.replace("[[import]]\n", '[[import]]\nkey = "sha256:' + "b" * 64
                                            + '"\n', 1), encoding="utf-8")
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_tool",
                         "--update")
        expect("land_module/key-refused", code, text, True, "publisher key", results)
        # 8. Called with no path argument: prints its docstring and exits 2.
        code, text = run(repo, LAND_MODULE)
        if code != 2 or not text.strip():
            results.append(f"FAIL gate-test land_module/no-args-usage: with no argument it exited {code} "
                           f"and printed {len(text.strip())} character(s); a gate prints its "
                           f"docstring and exits 2")


def case_exchange_skills(repo: Path, results: list[str]) -> None:
    """A lock entry may name the skills that landed with its module, and need not name a publisher key."""
    good_hash = "sha256:" + "c" * 64
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "modules" / "m_x").mkdir(parents=True)
        entry = ('[[import]]\nfrom = "/elsewhere/repo@abc"\npath = "modules/m_x"\nstamp = "v40"\n'
                 f'hash = "{good_hash}"\n')
        # 1. No key, no skills: legal.
        write(root, "adhd.lock", entry)
        code, text = run(repo, CHECK_EXCHANGE, str(root))
        expect("exchange/no-key-legal", code, text, False, "", results)
        # 2. A skill that is not a skill folder path fails with lock-skill-shape.
        write(root, "adhd.lock", entry + 'skills = ["tool-shape"]\n')
        code, text = run(repo, CHECK_EXCHANGE, str(root))
        expect("exchange/skill-shape", code, text, True, "FAIL lock-skill-shape", results)
        # 3. A well-shaped skill the tree does not hold fails with lock-skill-missing.
        write(root, "adhd.lock", entry + 'skills = [".agents/skills/domain-pattern/tool-shape"]\n')
        code, text = run(repo, CHECK_EXCHANGE, str(root))
        expect("exchange/skill-missing", code, text, True, "FAIL lock-skill-missing", results)
        # 4. The skill present, the entry is legal again.
        write(root, f"{SKILLS_ROOT}/domain-pattern/tool-shape/SKILL.md", "# tool shape\n")
        code, text = run(repo, CHECK_EXCHANGE, str(root))
        expect("exchange/skill-legal", code, text, False, "", results)
        # 5. A key that is present must still be a fingerprint.
        write(root, "adhd.lock", entry + 'key = "not-a-fingerprint"\n')
        code, text = run(repo, CHECK_EXCHANGE, str(root))
        expect("exchange/key-shape", code, text, True, "FAIL lock-hash", results)

def case_worker_machine(repo: Path, results: list[str]) -> None:
    """The argument of the worker-file gate is a machine folder: the folder that
    holds `models.toml` and the `workers` folder whose folders hold the worker
    records. A machine folder with no `workers` folder is one nothing has
    dispatched to yet - the first dispatch opens it - and a path that is not
    there is a machine holding no worker folder, which is legal, because no
    project keeps a worker file of its own."""
    if not (repo / CHECK_WORKER_FILE).is_file():
        return
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write(root, "models.toml",
              '[qwen-coder]\nmodel_name = "Qwen3-Coder-480B"\ncontext_tokens = 262144\n'
              'thinking = true\ncost = "free"\n')
        worker = root / "workers" / "qwen-3-coder"
        write(worker, "WORKER.md", A_BASE.format(name="qwen-3-coder"))
        write(worker, "code-edit.md",
              A_TYPE.format(type="code-edit",
                            last_run="Last run: 2026-11-30, run 20261130-1015, config 0f1e2d3c4b5a",
                            probed="Probed: 2026-11-30, by run 20261130-1015, config 0f1e2d3c4b5a",
                            clean_runs="Clean runs: 1 (config 0f1e2d3c4b5a)", ready="untested"))
        # 1. The machine folder as it stands: clean.
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/machine-clean", code, text, False, "", results)
        # 2. The same folder with its `workers` folder removed: a machine no
        #    dispatch has reached, said in a WARN line, and clean.
        shutil.rmtree(root / "workers")
        code, text = run(repo, CHECK_WORKER_FILE, str(root))
        expect("check_worker_file/workers-folder-missing", code, text, False,
               "WARN workers-folder-missing", results)
        # 3. A machine folder that is not on this machine at all: one WARN line,
        #    and clean.
        code, text = run(repo, CHECK_WORKER_FILE, str(root / "no-such-machine"))
        expect("check_worker_file/machine-folder-missing", code, text, False,
               "WARN machine-folder-missing", results)

def case_land_entry(repo: Path, results: list[str]) -> None:
    """An entry is one file with no charter. It is landed as the file it is, pinned by its hash, and a hand
    edit of it fails the check; a file of another name under _entries/ is refused."""
    with tempfile.TemporaryDirectory() as source_td, tempfile.TemporaryDirectory() as target_td:
        source, target = Path(source_td), Path(target_td)
        subprocess.run(["git", "init", "-q", str(source)], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "--allow-empty", "-m", "init"], check=True)
        write(source, "modules/_entries/e_small.py", "VALUE = 1\n")
        write(source, "modules/_entries/not_an_entry.py", "VALUE = 2\n")
        subprocess.run(["git", "-C", str(source), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "-m", "source"], check=True)
        write(target, "AGENTS.md", "# target\n\n<!-- adhd:framework-charter v40 | verbatim framework block -->\n"
              "Block.\n<!-- /adhd:framework-charter -->\n")
        code, text = run(repo, LAND_MODULE, str(source), "pin", "modules/_entries/e_small.py")
        expect("land_module/pin-entry", code, text, False, "skills = []", results)
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source),
                         "modules/_entries/not_an_entry.py")
        expect("land_module/entry-refused", code, text, True, "REFUSED", results)
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_entries/e_small.py")
        expect("land_module/entry-landed", code, text, False, "landed modules/_entries/e_small.py", results)
        if not (target / "modules/_entries/e_small.py").is_file() or \
                (target / "modules/_entries/e_small.py").read_text() != "VALUE = 1\n":
            results.append("FAIL gate-test land_module/entry-content: the entry did not arrive as the file it is")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("land_module/entry-clean", code, text, False, "", results)
        write(target, "modules/_entries/e_small.py", "VALUE = 99\n")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("land_module/entry-edited", code, text, True, "FAIL lock-content", results)


def case_land_lockstep(repo: Path, results: list[str]) -> None:
    """A module lands, updates and unlands in lockstep with its bound procedures, patterns and custom hook lines."""
    with tempfile.TemporaryDirectory() as source_td, tempfile.TemporaryDirectory() as target_td:
        source, target = Path(source_td), Path(target_td)
        subprocess.run(["git", "init", "-q", str(source)], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "--allow-empty", "-m", "init"], check=True)
        write(source, "modules/_libraries/l_dep/AGENTS.md", "# l_dep\n")
        write(source, "modules/m_ops/AGENTS.md", "# m_ops\n")
        write(source, "modules/m_ops/run.py", "V = 1\n")
        write(source, f"{SKILLS_ROOT}/ops-procedure/run-ops/SKILL.md",
              "---\nname: run-ops\nmetadata:\n  category: ops-procedure\n  version: \"1\"\n"
              "  module: \"modules/m_ops\"\n  requires: \"ops-shape\"\n  gates: \"check_ops\"\n---\n# Run ops v1\n")
        write(source, f"{SKILLS_ROOT}/ops-pattern/ops-shape/SKILL.md",
              "---\nname: ops-shape\nmetadata:\n  category: ops-pattern\n  version: \"1\"\n"
              "  requires: \"\"\n  gates: \"check_ops\"\n  applies-to: \"~/.config/ops.toml\"\n---\n# Ops shape v1\n")
        write(source, f"{SKILLS_ROOT}/ops-pattern/ops-shape/scripts/check_ops.py",
              '"""check_ops - the gate of the ops-shape pattern skill."""\n')
        write(source, f"{SKILLS_ROOT}/ops-pattern/old-shape/SKILL.md",
              "---\nname: old-shape\nmetadata:\n  category: ops-pattern\n  version: \"1\"\n"
              "  module: \"modules/m_ops\"\n  gates: \"check_old\"\n  applies-to: \"~/.config/old.toml\"\n---\n# Old\n")
        write(source, f"{SKILLS_ROOT}/ops-pattern/old-shape/scripts/check_old.py",
              '"""check_old - the gate of the old-shape pattern skill."""\n')
        write(source, ".githooks/pre-commit",
              "#!/usr/bin/env bash\n"
              "python3 .agents/skills/ops-pattern/ops-shape/scripts/check_ops.py \"${HOME}/.config/ops\" || fail=1\n"
              "python3 .agents/skills/ops-pattern/old-shape/scripts/check_old.py . || fail=1\n")
        subprocess.run(["git", "-C", str(source), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "-m", "v1"], check=True)
        write(target, "AGENTS.md", "# target\n\n<!-- adhd:framework-charter v57 | verbatim -->\nB\n<!-- /adhd:framework-charter -->\n")
        write(target, ".githooks/pre-commit", "#!/usr/bin/env bash\npython3 base.py . || fail=1\n")
        # 1. Land dependency then m_ops: procedure + required pattern + direct pattern all arrive, with custom hook arg.
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/_libraries/l_dep")
        expect("lockstep/land-dep", code, text, False, "landed modules/_libraries/l_dep", results)
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/m_ops",
                         "--wire", "modules/_libraries/l_dep")
        expect("lockstep/land-ops", code, text, False, "landed modules/m_ops and 3 skill(s)", results)
        hook_text = (target / ".githooks/pre-commit").read_text(encoding="utf-8")
        if 'check_ops.py "${HOME}/.config/ops" || fail=1' not in hook_text:
            results.append("FAIL gate-test lockstep/custom-hook-arg: source hook invocation arguments were not preserved")
        if "ops-procedure/run-ops/scripts" in hook_text:
            results.append("FAIL gate-test lockstep/no-bogus-proc-hook: invented a nonexistent script under procedure skill")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("lockstep/check-v1", code, text, False, "", results)
        # 2. Upstream updates skill content and drops old-shape; --update updates skills and removes old skill + hook line.
        write(source, "modules/m_ops/run.py", "V = 2\n")
        write(source, f"{SKILLS_ROOT}/ops-procedure/run-ops/SKILL.md",
              "---\nname: run-ops\nmetadata:\n  category: ops-procedure\n  version: \"2\"\n"
              "  module: \"modules/m_ops\"\n  requires: \"ops-shape\"\n  gates: \"check_ops\"\n---\n# Run ops v2\n")
        shutil.rmtree(source / SKILLS_ROOT / "ops-pattern/old-shape")
        subprocess.run(["git", "-C", str(source), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(source), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                        "-m", "v2"], check=True)
        code, text = run(repo, LAND_MODULE, str(target), "land", "--from", str(source), "modules/m_ops",
                         "--wire", "modules/_libraries/l_dep", "--update")
        expect("lockstep/update-v2", code, text, False, "removed 1 unbound skill(s)", results)
        if "# Run ops v2" not in (target / SKILLS_ROOT / "ops-procedure/run-ops/SKILL.md").read_text(encoding="utf-8"):
            results.append("FAIL gate-test lockstep/skill-not-updated: --update did not replace owned skill with v2")
        if (target / SKILLS_ROOT / "ops-pattern/old-shape").exists():
            results.append("FAIL gate-test lockstep/dropped-skill-remains: --update did not remove unbound skill")
        hook_text = (target / ".githooks/pre-commit").read_text(encoding="utf-8")
        if "check_old.py" in hook_text:
            results.append("FAIL gate-test lockstep/dropped-hook-remains: --update left stale hook line")
        code, text = run(repo, LAND_MODULE, str(target), "--check")
        expect("lockstep/check-v2", code, text, False, "", results)
        # 3. Unland refuses while wired; unland m_ops removes module, skills and hook lines; then unland l_dep clears lockfile.
        code, text = run(repo, LAND_MODULE, str(target), "unland", "modules/_libraries/l_dep")
        expect("lockstep/unland-wired-refused", code, text, True, "REFUSED", results)
        code, text = run(repo, LAND_MODULE, str(target), "unland", "modules/m_ops")
        expect("lockstep/unland-ops", code, text, False, "unlanded modules/m_ops and removed 2 skill(s)", results)
        if (target / "modules/m_ops").exists() or (target / SKILLS_ROOT / "ops-procedure/run-ops").exists():
            results.append("FAIL gate-test lockstep/unland-leftovers: module or owned skills survived unland")
        if "check_ops.py" in (target / ".githooks/pre-commit").read_text(encoding="utf-8"):
            results.append("FAIL gate-test lockstep/unland-hook-leftover: hook line survived unland")
        code, text = run(repo, LAND_MODULE, str(target), "unland", "modules/_libraries/l_dep")
        expect("lockstep/unland-dep", code, text, False, "unlanded modules/_libraries/l_dep", results)
        if (target / "adhd.lock").exists():
            results.append("FAIL gate-test lockstep/empty-lock-remains: empty adhd.lock was not removed")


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
             case_config_gate, case_gitignore_gate, case_product_files_gate,
             case_exchange_gate, case_task_file_gate, case_worker_file_gate, case_models_gate,
             case_framework_set_gate,
             case_land_module_gate, case_land_entry, case_land_lockstep, case_exchange_skills,
             case_worker_machine)
    for fn in cases:
        fn(repo, results)
    for line in results:
        print(line)
    print(f"run_gate_tests: {len(cases)} case group(s), "
          f"{'CLEAN' if not results else f'{len(results)} failure(s)'}")
    return 1 if results else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
