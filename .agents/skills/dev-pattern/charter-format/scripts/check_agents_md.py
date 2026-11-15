#!/usr/bin/env python3
"""check_agents_md.py - the gate of the charter-format pattern skill: structural
validator for AGENTS.md charters.

An AGENTS.md file is called a "charter" in this repo. Kind is inferred from
path: repo-root AGENTS.md = root constitution; any AGENTS.md directly in a
module directory under modules/ (m_, x_, b_, l_ or c_, any nesting depth) =
module charter - one shape for every kind of module.
Validates fixed sections per kind per
references/charter-sections.md in the charter-format pattern skill, and warns when a
module charter's character count suggests its length is worth a second look.
Also flags charters that mention a specific sibling/child module directory
name (an "inventory leak" - charters carry rules, not facts about other
modules). Stdlib only.

Usage:
  python3 check_agents_md.py <repo-root>
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

SECTIONS = {
    # root: the project half (Part II) uses ### subsections under a
    # "## Part II" heading; framework sections (Part I) arrive verbatim
    # via the framework block and are checked separately.
    "root": ["## Part II", "### What this repo is", "### Repository layout",
             "### Root names", "### Enforcement gates", "### Skills index"],
    # module: one shape for every module charter, any kind, any nesting depth.
    "module": ["## Purpose", "## Public surface", "## Ports", "## Inside", "## Never here",
               "## Local rules"],
}
MODULE_PREFIXES = ("m_", "x_", "b_", "l_", "c_")
# Length: measured in characters, warned on, never failed. A line count cannot
# measure a charter, because charters forbid hand-wrapped lines - one "line" is
# a paragraph of any length, so capping lines rewards merging bullets into
# denser ones and leaves the reader worse off. Characters cannot be merged away.
# The threshold is a prompt to justify the length, not a budget to fit inside:
# a long charter that earns it stays long, and the warning is how a human gets
# asked. Module charters only - the root's framework block is verbatim from the
# seed, so its length is not the project's to answer for.
WARN_CHARS = {"module": 4000}
FRONTMATTER_RE = re.compile(r"^---\s*$", re.M)
FRAMEWORK_BLOCK_RE = re.compile(
    r"<!--\s*adhd:framework-charter\b[^>]*?-->(.*?)<!--\s*/adhd:framework-charter\s*-->",
    re.S,
)
SEED_REL = Path(".agents/skills/dev-pattern/charter-format/assets/framework-charter.md.tmpl")


PLACEHOLDER_RE = re.compile(r"(?<![\w`])__[A-Z][^\n]*?__(?![\w`])")


def leftover_placeholders(text: str) -> list[tuple[int, str]]:
    """Template placeholders - double underscores around text opening with a
    capital letter - left outside fenced code and inline code."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out += [(n, m.group(0)) for m in PLACEHOLDER_RE.finditer(re.sub(r"`[^`]*`", "", line))]
    return out


def _seed_framework_text(repo: Path) -> str | None:
    """Framework block canonical text: the seed template minus its comment header."""
    seed = repo / SEED_REL
    if not seed.is_file():
        return None
    text = seed.read_text(encoding="utf-8").strip()
    if text.startswith("<!--"):
        text = text.split("-->", 1)[1] if "-->" in text else text
    return text.strip()


def layer_for(repo: Path, charter: Path) -> str | None:
    rel = charter.relative_to(repo)
    parts = rel.parts
    if parts == ("AGENTS.md",):
        return "root"
    if len(parts) >= 2 and parts[0] == "modules" and parts[-2].startswith(MODULE_PREFIXES):
        return "module"  # any module directory, any kind, any nesting depth
    return None


def check_charter(repo: Path, charter: Path, module_dirs: set[str]) -> tuple[str, list[str], list[str]]:
    layer = layer_for(repo, charter)
    if layer is None:
        return "?", [f"{charter}: not at a recognized layer (root, or a module directory "
                     f"named m_, x_, b_, l_ or c_)"], []
    v: list[str] = []
    w: list[str] = []
    text = charter.read_text(encoding="utf-8")
    for n, ph in leftover_placeholders(text):
        v.append(f"{charter}:{n}: template placeholder {ph} left in - replace it with the real content")
    if FRONTMATTER_RE.match(text):
        v.append(f"{charter}: frontmatter not allowed in charters (prose only)")
    for sec in SECTIONS[layer]:
        if sec not in text:
            v.append(f"{charter}: {layer} charter missing section '{sec}'")
    limit = WARN_CHARS.get(layer)
    if limit and len(text) > limit:
        rel = charter.relative_to(repo)
        w.append(f"WARN weight {rel}: {layer} charter runs {len(text)} characters, past "
                 f"{limit} - this is not a request to trim it. It is injected every time "
                 f"someone touches this subtree, so decide whether the length is worth "
                 f"that, and move anything that is depth rather than rule into a skill "
                 f"reference or a docstring")
    # inventory leak: naming another module directory inside prose
    for name in sorted(module_dirs):
        if name == charter.parent.name:
            continue
        if re.search(r"\b" + re.escape(name) + r"\b", text):
            v.append(f"{charter}: names module '{name}' - charters carry rules, not facts about other "
                     f"modules; who imports whom is generated into REGISTRY.md")
    # root only: the framework block must be present and verbatim vs the seed
    if layer == "root":
        seed_text = _seed_framework_text(repo)
        if seed_text is None:
            v.append(f"{charter}: framework seed template missing at {SEED_REL}")
        else:
            m = FRAMEWORK_BLOCK_RE.search(text)
            if not m:
                v.append(f"{charter}: root charter missing the adhd:framework-charter block "
                         f"- compose it verbatim from {SEED_REL}")
            elif m.group(1).strip() != seed_text:
                v.append(f"{charter}: framework block drifted from the seed - replace it "
                         f"wholesale from {SEED_REL} (never edit inside the markers)")
    return layer, v, w


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    if not repo.is_dir():
        print(f"error: {repo} is not a directory")
        return 2
    charters = [repo / "AGENTS.md"] + sorted(
        p for p in (repo / "modules").rglob("AGENTS.md")
        if ".history" not in p.parts and "__pycache__" not in p.parts
    ) if (repo / "modules").is_dir() else [repo / "AGENTS.md"]
    charters = [c for c in charters if c.is_file()]
    if not charters:
        print("no AGENTS.md charters found (root or modules/**)")
        return 0
    module_dirs: set[str] = set()
    for _here, dirs, _files in os.walk(repo / "modules"):
        dirs[:] = [d for d in dirs if d not in ("internal", "__pycache__", "node_modules")
                   and not d.startswith(".")]
        module_dirs |= {d for d in dirs if d.startswith(MODULE_PREFIXES) and len(d) > 2}
    violations: list[str] = []
    warnings: list[str] = []
    counts: dict[str, int] = {}
    for c in charters:
        layer, v, w = check_charter(repo, c, module_dirs)
        counts[layer] = counts.get(layer, 0) + 1
        violations += v
        warnings += w
    for line in warnings:
        print(line)
    for line in violations:
        print("FAIL " + line)
    summary = ", ".join(f"{k}:{v}" for k, v in sorted(counts.items()))
    print(f"checked {len(charters)} charter(s) ({summary}), {len(violations)} violation(s), "
          f"{len(warnings)} warning(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
