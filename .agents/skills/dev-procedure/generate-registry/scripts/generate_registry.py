#!/usr/bin/env python3
"""generate_registry.py - writes REGISTRY.md, the generated index of the repo.

Projects what exists into one file: modules, skills (with descriptions, so the
table works as a catalog for harnesses that never discovered the skills tree),
gates and the scripts they resolve to, pattern skills, and blueprint statuses.
Facts only - this script never judges whether anything is correct, which is what
it got wrong before: it used to print "check_skill will fail" next to gates that
passed, because it was guessing another gate's verdict instead of reporting what
it found.

Module facts come from verify_modules --emit-facts rather than a second walk of the
tree, so "what counts as a module" has exactly one implementation.

Contracts shared with all gates: stdlib only; exit 0 = clean; every violation
prints as 'FAIL <subject>: <reason>'.

Usage:
  python3 generate_registry.py <repo-root> --write    # regenerate REGISTRY.md
  python3 generate_registry.py <repo-root> --check    # fail if REGISTRY.md is stale
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

SKILLS_ROOT = ".agents/skills"
LINT_MODULES = f"{SKILLS_ROOT}/dev-pattern/module-shape/scripts/verify_modules.py"
SELF = f"{SKILLS_ROOT}/dev-procedure/generate-registry/scripts/generate_registry.py"

GATE_REVIEW = "review"
STATUS_RE = re.compile(r"^Status:\s*(.+?)\s*$", re.M)


def module_facts(repo: Path) -> dict:
    """Ask the module linter what modules exist, who imports whom, and which
    應當 warnings stand - it owns those definitions."""
    script = repo / LINT_MODULES
    if not script.is_file():
        raise SystemExit(f"FAIL registry {LINT_MODULES}: missing - the module facts come from it")
    out = subprocess.run([sys.executable, str(script), str(repo), "--emit-facts"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"FAIL registry {LINT_MODULES}: --emit-facts failed:\n{out.stderr.strip()}")
    return json.loads(out.stdout)


def frontmatter(text: str) -> dict:
    """The YAML subset skills use: flat keys, a folded description, metadata map."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    keys: dict = {}
    meta: dict = {}
    folded: list[str] = []
    cur = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        top = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if top and not line.startswith(" "):
            if cur == "description" and folded:
                keys["description"] = " ".join(folded)
                folded = []
            cur = top.group(1)
            val = top.group(2).strip()
            if val not in (">", "|", ">-", "|-"):
                keys[cur] = val.strip('"')
            continue
        if cur == "description" and line.strip():
            folded.append(line.strip())
        elif cur == "metadata" and line.startswith("  "):
            mm = re.match(r"^\s+([a-z-]+):\s*(.*)$", line)
            if mm:
                meta[mm.group(1)] = mm.group(2).strip().strip('"')
    if cur == "description" and folded:
        keys["description"] = " ".join(folded)
    keys["metadata"] = meta
    return keys


def first_sentence(text: str, limit: int = 150) -> str:
    text = " ".join(text.split())
    cut = text.find(". ")
    if 0 < cut < limit:
        return text[:cut + 1]
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "..."


def skill_rows(repo: Path) -> list[dict]:
    rows = []
    sk = repo / SKILLS_ROOT
    if not sk.is_dir():
        return rows
    for md in sorted(sk.glob("*/*/SKILL.md")):
        keys = frontmatter(md.read_text(encoding="utf-8"))
        meta = keys.get("metadata", {})
        desc = " ".join(keys.get("description", "").split())
        question, _, rest = desc.partition("? ")
        rows.append({
            "path": md.parent.relative_to(repo).as_posix(),
            "name": keys.get("name") or md.parent.name,
            "category": meta.get("category", "?"),
            "kind": meta.get("category", "?").rsplit("-", 1)[-1],
            "version": meta.get("version", "?"),
            "gates": meta.get("gates", ""),
            "applies_to": meta.get("applies-to", ""),
            "hooks": [h.strip() for h in meta.get("hooks", "").split(",") if h.strip()],
            "description": first_sentence(desc),
            "question": question + "?" if rest else "",
            "trigger": first_sentence(rest) if rest else "",
        })
    return rows


def resolve_gate(repo: Path, gate: str) -> str:
    """One resolution rule, stated once: <any skill>/scripts/<gate>.(py|sh)."""
    if gate == GATE_REVIEW:
        return "(judgement - no script by design)"
    for ext in (".py", ".sh"):
        hits = sorted((repo / SKILLS_ROOT).glob(f"*/*/scripts/{gate}{ext}"))
        if hits:
            return hits[0].relative_to(repo).as_posix()
    return "(not bundled in this repo)"


def gate_rows(repo: Path, skills: list[dict]) -> list[tuple[str, str, str]]:
    seen: dict[str, tuple[str, list[str]]] = {}
    for s in skills:
        for g in [x.strip() for x in s["gates"].split(",") if x.strip()]:
            script, users = seen.setdefault(g, (resolve_gate(repo, g), []))
            users.append(s["name"])
    return [(g, script, ", ".join(sorted(users))) for g, (script, users) in sorted(seen.items())]


def blueprint_rows(repo: Path) -> list[tuple[str, str, str]]:
    rows = []
    pl = repo / "blueprints"
    if not pl.is_dir():
        return rows
    for md in sorted(pl.rglob("*.md")):
        st = STATUS_RE.search(md.read_text(encoding="utf-8"))
        rows.append((md.parent.name, md.name,
                     (st.group(1).rstrip(".") if st else "(no status line)").lower()))
    return rows






def render_table(heading: list[str], header: str, rows: list[str]) -> list[str]:
    """A section of the index: its prose, its table, and a row of dashes when
    the projection has nothing to project. A table with a header and no rows
    reads as a table to a harness and as nothing to a reader, so an empty
    projection is shown as an empty table, never as a blank section."""
    cells = header.strip().strip("|").split("|")
    out = heading + [header, "|" + "|".join(["---"] * len(cells)) + "|"]
    return out + (rows or ["| " + " | ".join(["-"] * len(cells)) + " |"])


def render(repo: Path) -> str:
    skills = skill_rows(repo)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = [f"# REGISTRY.md - generated index (do not edit by hand; regenerate: `python3 {SELF} . --write`)",
           "", f"_generated: {now}_", "",
           "## Modules", "", "| path | kind | charter | note |", "|---|---|---|---|"]
    facts = module_facts(repo)
    kinds = {m["path"]: m["kind"] for m in facts["modules"]}
    for m in facts["modules"]:
        charter = "-" if m["kind"] == "entry" else ("yes" if m["charter"] else "no")
        out.append(f"| {m['path']} | {m['kind']} | {charter} | {m['note']} |")
    imports = facts["imports"]
    out += ["", "## Who imports whom", "",
            "What each binding and entry imports, and which of them import each operation.", "",
            "| binding or entry | imports |", "|---|---|"]
    users = [p for p in imports if kinds.get(p) in ("binding", "entry")]
    out += [f"| {p} | {', '.join(imports[p])} |" for p in users] or ["| - | - |"]
    out += ["", "| operation | imported by bindings and entries |", "|---|---|"]
    by: dict[str, list[str]] = {}
    for p in users:
        for dst in imports[p]:
            if kinds.get(dst) == "operation":
                by.setdefault(dst, []).append(p)
    out += [f"| {op} | {', '.join(sorted(srcs))} |" for op, srcs in sorted(by.items())] or ["| - | - |"]
    out += ["", "## 應當 warnings", "",
            "Structure that ought to change. They never fail a commit; a binding's charter keeps one "
            "by naming it under Kept warnings with the reason.", "",
            "| module | warning | detail | kept |", "|---|---|---|---|"]
    out += [f"| {w['module']} | {w['code']} | {w['detail']} | {'yes' if w['kept'] else 'no'} |"
            for w in facts["warnings"]] or ["| - | - | none | - |"]
    hook_order = ("before-work", "implement", "after-work")
    hook_rows: list[str] = []
    for stage in hook_order:
        for s in skills:
            if s["kind"] != "pattern" and stage in s["hooks"]:
                hook_rows.append(f"| {stage} | {s['name']} | {s['category']} | {s['description'] or '-'} |")
    out += render_table(
        ["", "## Workflow hooks", "",
         "Optional procedure skills bound to framework workflow stages (before-work, implement, after-work). "
         "Open a matching skill when its When condition holds; a hooked procedure never overrides Part I.", ""],
        "| hook | skill | category | when |",
        hook_rows,
    )
    out += ["", "## Skills", "",
            "Procedure skills. Read this table before starting work; open the SKILL.md of anything that "
            "matches the task. Pattern skills are listed under Patterns below.",
            "", "| name | category | version | gates | what it is for |", "|---|---|---|---|---|"]
    for s in skills:
        if s["kind"] != "pattern":
            out.append(f"| {s['name']} | {s['category']} | {s['version']} | {s['gates'] or '-'} | {s['description'] or '-'} |")
    out += ["", "## Gates", "", "| gate | script | named by |", "|---|---|---|"]
    for g, script, users in gate_rows(repo, skills):
        out.append(f"| {g} | {script} | {users} |")
    out += ["", "## Patterns", "",
            "Pattern skills. Before solving anything that smells recurring, find the question you are "
            "asking here; open the SKILL.md of a match and use it as-is.", ""]
    pats = [s for s in skills if s["kind"] == "pattern"]
    if pats:
        out += ["| answers | pattern | category | applies to | enforced by | when to use it |",
                "|---|---|---|---|---|---|"]
        out += [f"| {s['question'] or '-'} | {s['name']} | {s['category']} | `{s['applies_to'] or '-'}` "
                f"| {s['gates'] or '-'} | {s['trigger'] or '-'} |" for s in pats]
    else:
        out.append("(none registered yet)")
    out += render_table(["", "## Blueprints", ""], "| blueprint folder | file | status |",
                        [f"| {folder} | {fname} | {st} |" for folder, fname, st in blueprint_rows(repo)])
    return "\n".join(out) + "\n"


def content_only(text: str) -> str:
    """Provenance is not content: the timestamp line never decides staleness."""
    return "\n".join(l for l in text.splitlines() if not l.startswith("_generated:"))


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[2] not in ("--write", "--check"):
        print(__doc__)
        return 2
    repo = Path(argv[1]).resolve()
    registry = repo / "REGISTRY.md"
    fresh = render(repo)
    if argv[2] == "--write":
        registry.write_text(fresh, encoding="utf-8")
        print(f"generate_registry: REGISTRY.md written ({len(fresh.splitlines())} lines)")
        return 0
    violations = []
    if not registry.is_file():
        violations.append("FAIL registry REGISTRY.md: missing - generate it with --write")
    elif content_only(registry.read_text(encoding="utf-8")) != content_only(fresh):
        violations.append("FAIL registry REGISTRY.md: stale - regenerate with --write "
                          "(hand edits are never the fix)")
    for line in violations:
        print(line)
    print(f"generate_registry: {'CLEAN' if not violations else f'{len(violations)} violation(s)'}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
