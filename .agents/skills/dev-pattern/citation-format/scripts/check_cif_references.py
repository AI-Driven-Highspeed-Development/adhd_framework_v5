#!/usr/bin/env python3
"""check_cif_references.py - the gate of the citation-format pattern skill.

Walks the agent artifacts (root + module AGENTS.md, skills' SKILL.md and
references/*.md, blueprints/**/*.md; pattern skills are skills) and fails when a reference
has gone stale:

1. Markdown relative links that do not resolve to files on disk.
2. "law N" / "module law N" citations where N exceeds the number of laws
   actually numbered in the root charter's module-system section, or where
   law N is retired there (its line opens with *Retired.*). Blueprints may
   cite a retired law, since they describe what changed; charters and skills
   may not.
3. Charter quotes - text quoted near an attribution to the charter (a law
   number, "root charter", "the constitution") - that is not an exact
   substring of the charter. Covers the whole charter, not just the laws:
   a paraphrase of the storage rules rots exactly like a paraphrased law.
4. Any sign of a permanent store of past decisions - a decisions/
   directory, or a decisions/D<n> citation. The framework records a
   decided question in its blueprint and then moves it into the rule that
   enforces it; a standing store of past answers is the reinvention this
   check exists to block, and a leftover id points at nothing.
5. A repository path written in backticks in a skill (SKILL.md or
   references/*.md) that does not exist: one starting modules/, project/,
   blueprints/, .agents/, .githooks/ or .github/, outside fenced code, with
   no placeholder in it (<, >, *, {, $, __, ...). The bare layout folders
   the charter draws, such as project/state/, are not checked, since a
   fresh clone may not have them yet. Skills are copied into every project,
   so a path only one project has breaks in all the others.

Excluded by constitution: README.md (human ad-hoc file) and REGISTRY.md
(generated - freshness is generate_registry's job). Contracts shared with all
gates: stdlib only; exit 0 = clean; FAIL lines explain and point home.

Usage: python3 check_cif_references.py <repo-root>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:#[^)]*)?\)")
LAW_CITE_RE = re.compile(r"\b(?:module )?law (\d+)\b")
# A charter quote is quoted text near an attribution. Both orders occur in practice:
# 'law 5 says "..."' and '"..." (root charter, Operating discipline)'.
ATTRIB = r"(?:(?:module )?law \d+|root charter|the constitution|charter, Part)"
QUOTE_AFTER_RE = re.compile(ATTRIB + r"[^\"\n]{0,120}?\"([^\"\n]{16,})\"", re.I)
QUOTE_BEFORE_RE = re.compile(r"\"([^\"\n]{16,})\"[^\"\n]{0,120}?" + ATTRIB, re.I)
DECISION_CITE_RE = re.compile(r"\bdecisions/D(\d+)\b")
SKILLS_ROOT = ".agents/skills"
PATH_ROOTS = ("modules/", "project/", "blueprints/", ".agents/", ".githooks/", ".github/")
LAYOUT_DIRS = {"modules/", "project/", "project/config/", "project/state/", "project/share/",
               "project/playground/", "blueprints/", ".agents/skills/", ".githooks/",
               ".github/workflows/"}
PLACEHOLDER_IN_PATH = re.compile(r"[\s<>*{}$]|__|\.\.\.")


def agent_files(repo: Path) -> list[Path]:
    files = []
    root_charter = repo / "AGENTS.md"
    if root_charter.is_file():
        files.append(root_charter)
    if (repo / "modules").is_dir():
        files += [p for p in (repo / "modules").rglob("AGENTS.md") if "internal" not in p.parts]
    if (repo / SKILLS_ROOT).is_dir():
        files += sorted((repo / SKILLS_ROOT).glob("*/*/SKILL.md"))
        files += sorted((repo / SKILLS_ROOT).glob("*/*/references/*.md"))
    if (repo / "blueprints").is_dir():
        files += sorted((repo / "blueprints").rglob("*.md"))
    return files


def charter_text(repo: Path) -> tuple[str, int, set[int]]:
    """Quotes are checked against the whole charter; the law count and the
    retired laws come from the numbered list in the module-system section."""
    text = (repo / "AGENTS.md").read_text(encoding="utf-8")
    m = re.search(r"### The module system(.*?)(?=\n### |\Z)", text, re.S)
    items = re.findall(r"^(\d+)\. (.*)$", m.group(1), re.M) if m else []
    retired = {int(num) for num, body in items if body.startswith("*Retired.*")}
    return text, len(items), retired


def check_links(repo: Path, f: Path, violations: list[str]) -> None:
    text = f.read_text(encoding="utf-8")
    for target in MD_LINK_RE.findall(text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = (f.parent / target).resolve()
        if not resolved.exists():
            violations.append(f"FAIL link {f.relative_to(repo)}: [{target}] does not exist on disk")


def check_laws(repo: Path, f: Path, charter: str, n_laws: int, retired: set[int],
               violations: list[str]) -> None:
    if not charter or f.resolve() == (repo / "AGENTS.md").resolve():
        return  # the charter does not cite itself
    text = f.read_text(encoding="utf-8")
    in_blueprint = f.resolve().is_relative_to((repo / "blueprints").resolve())
    for m in LAW_CITE_RE.finditer(text):
        if int(m.group(1)) > n_laws:
            violations.append(f"FAIL law-cite {f.relative_to(repo)}: cites law {m.group(1)} "
                              f"but the charter numbers {n_laws} laws")
        elif int(m.group(1)) in retired and not in_blueprint:
            violations.append(f"FAIL law-cite {f.relative_to(repo)}: cites law {m.group(1)}, "
                              f"which the charter has retired - cite the law that replaced it")
    for rx in (QUOTE_AFTER_RE, QUOTE_BEFORE_RE):
        for m in rx.finditer(text):
            quote = m.group(1)
            if quote not in charter:
                violations.append(f"FAIL charter-quote {f.relative_to(repo)}: quoted text "
                                  f"{quote[:56]!r} is attributed to the charter but is not a "
                                  f"verbatim excerpt of it")


def check_code_paths(repo: Path, f: Path, violations: list[str]) -> None:
    rel = f.relative_to(repo).as_posix()
    if not rel.startswith(SKILLS_ROOT + "/"):
        return
    fenced = False
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        for span in re.findall(r"`([^`]+)`", line):
            if not span.startswith(PATH_ROOTS) or PLACEHOLDER_IN_PATH.search(span) \
                    or span in LAYOUT_DIRS:
                continue
            if not (repo / span).exists():
                violations.append(f"FAIL path {rel}:{n}: `{span}` does not exist - a skill is "
                                  f"copied into every project, so it names only paths the "
                                  f"framework ships, or writes a pattern such as "
                                  f"modules/<module_path>/")


def check_decision_cites(repo: Path, f: Path, violations: list[str]) -> None:
    for num in sorted(set(DECISION_CITE_RE.findall(f.read_text(encoding="utf-8"))), key=int):
        violations.append(f"FAIL decision-store {f.relative_to(repo)}: cites decisions/D{num}, but "
                          f"the framework keeps no store of past decisions - put the reason where "
                          f"the rule is enforced, or in the blueprint while the work is unfinished")


def check_no_decision_store(repo: Path, violations: list[str]) -> None:
    """A standing directory of past answers is the reinvention we block by name."""
    if (repo / "decisions").is_dir():
        violations.append("FAIL decision-store decisions/: a permanent store of past decisions "
                          "exists - nobody reaches it from the code that raised the question, so its "
                          "contents belong in the rule they constrain or in the blueprint of unfinished work")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    charter, n_laws, retired = charter_text(repo)
    violations: list[str] = []
    for f in agent_files(repo):
        check_links(repo, f, violations)
        check_laws(repo, f, charter, n_laws, retired, violations)
        check_decision_cites(repo, f, violations)
        check_code_paths(repo, f, violations)
    check_no_decision_store(repo, violations)
    for line in violations:
        print(line)
    print(f"check_cif_references: scanned {len(agent_files(repo))} agent files, "
          f"charter has {n_laws} laws, {len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
