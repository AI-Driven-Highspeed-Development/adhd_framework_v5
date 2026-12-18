#!/usr/bin/env python3
"""check_skill.py - the gate of the skill-format pattern skill: structural
validator for Agent Skills.

Validates the subset of the open Agent Skills specification
(https://agentskills.io/specification) that this repo uses, plus the house
extensions recorded in references/frontmatter-and-structure.md. The folder
name <area>-<kind> sets the kind: procedure skills need a verb-first name;
pattern skills need applies-to, a description opening with the question they
answer, and the pattern sections. Any skill that names a pattern skill in its
text lists it in requires or writes the name as a link.
Standard library only. Exits 0 when clean, 1 with a violation list otherwise.

Usage:
  python3 check_skill.py <path-to-skill-dir | path-to-skills-root>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

STANDARD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
HOUSE_KEYS = {"category", "version", "requires", "gates", "applies-to", "module", "hooks"}
AREAS = ("dev", "ops", "domain")
KINDS = ("procedure", "pattern")
CATEGORIES = {f"{a}-{k}" for a in AREAS for k in KINDS}
HOOKS = ("before-work", "implement", "after-work")
PATTERN_SECTIONS = ("## When", "## The way", "## Smells", "## Related", "## DONE means")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MODULE_NAME_RE = re.compile(r"^[mxblc]_[a-z0-9_]+$")
ENTRY_FILE_RE = re.compile(r"^e_[a-z0-9_]+\.py$")
MODULE_GROUPS = {"_libraries": "l_", "_contracts": "c_"}
# The closed verb set from references/frontmatter-and-structure.md. Closing it
# is not about having few verbs - most of these have one member. It is that an
# eighth verb costs an edit to the table, which is what did not happen when
# lint-, write- and add-a- each arrived alone.
VERBS = ("verify", "sancheck", "author", "create", "generate", "run", "implement")
MAX_NAME = 64
MAX_DESC = 1024
MAX_BODY_LINES = 500
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


PLACEHOLDER_RE = re.compile(r"(?<![\w`])__[A-Z][^\n]*?__(?![\w`])")


def valid_module_path(path: str) -> bool:
    """A module path under modules/: an operation/binding/extension directory,
    a library or contract under its grouping folder, or an entry file."""
    parts = path.strip("/").split("/")
    if len(parts) < 2 or parts[0] != "modules":
        return False
    if parts[1] == "_entries":
        return len(parts) == 3 and bool(ENTRY_FILE_RE.match(parts[2]))
    if parts[1] in MODULE_GROUPS:
        return (len(parts) == 3 and parts[2].startswith(MODULE_GROUPS[parts[1]])
                and bool(MODULE_NAME_RE.match(parts[2])))
    return all(MODULE_NAME_RE.match(part) for part in parts[1:])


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


def bare_mentions(body: str, name: str) -> list[int]:
    """Lines where `name` stands as a word outside any markdown link. A path
    segment (a slash before it) or a filename (a dot and a letter after it)
    is not a mention of the skill."""
    rx = re.compile(r"(?<![\w/.-])" + re.escape(name) + r"(?![\w-])(?!\.\w)")
    return [n for n, line in enumerate(body.splitlines(), 1) if rx.search(MD_LINK_RE.sub("", line))]


def links_to(body: str, name: str) -> bool:
    """A link whose path passes through a folder called `name` - the link gate
    fails it after a rename, which points the author back at this file."""
    return any(name in target.split("/") for target in MD_LINK_RE.findall(body))


def parse_frontmatter(text: str):
    """Parse our YAML subset: scalar `key: value` lines, `key: >` folded
    blocks, and a one-level nested map under `metadata:`. Returns
    (keys: dict, ok: bool, error: str)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, False, "no frontmatter block found"
    keys: dict[str, str] = {}
    meta: dict[str, str] = {}
    in_meta = False
    in_fold = None  # name of key currently collecting folded lines
    fold_buf: list[str] = []
    closed = False
    for line in lines[1:]:
        if in_fold is not None:
            if line.startswith("  ") or not line.strip():
                if line.strip():
                    fold_buf.append(line.strip())
                continue
            keys[in_fold] = " ".join(fold_buf).strip()
            in_fold = None
        if line.strip() == "---":
            closed = True
            break
        if not line.strip():
            continue
        indented = line.startswith(" ")
        m = re.match(r"^[\s]*([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            return {}, False, f"unparseable frontmatter line: {line.strip()!r}"
        key, val = m.group(1), m.group(2).strip()
        if indented:
            if not in_meta:
                return {}, False, f"unexpected nested key: {key!r} (only metadata: allows nesting)"
            if key not in HOUSE_KEYS:
                return {}, False, f"unknown metadata key: {key!r} (allowed: {sorted(HOUSE_KEYS)})"
            meta[key] = val.strip('"')
            continue
        if key == "metadata":
            in_meta = True
            if val:
                return {}, False, "metadata must be a nested map, not a scalar"
            continue
        in_meta = False
        if key not in STANDARD_KEYS:
            return {}, False, f"non-standard top-level key: {key!r} (extensions belong under metadata)"
        if val == ">":
            in_fold = key
            fold_buf = []
        else:
            keys[key] = val.strip('"')
    if in_fold is not None:
        keys[in_fold] = " ".join(fold_buf).strip()
    if not closed:
        return {}, False, "frontmatter not closed with ---"
    keys["metadata"] = meta  # type: ignore[assignment]
    return keys, True, ""


def check_skill_dir(skill_dir: Path, skills_root: Path | None, all_names: dict[str, Path]) -> list[str]:
    v: list[str] = []
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        return [f"{skill_dir}: missing SKILL.md"]
    text = md.read_text(encoding="utf-8")
    keys, ok, err = parse_frontmatter(text)
    if not ok:
        return [f"{md}: frontmatter invalid: {err}"]
    name = keys.get("name", "")
    desc = keys.get("description", "")
    meta: dict = keys.get("metadata", {})  # type: ignore[assignment]
    cat = meta.get("category", "")
    kind = cat.rsplit("-", 1)[-1] if cat in CATEGORIES else ""
    if not name:
        v.append(f"{md}: missing name")
    else:
        if len(name) > MAX_NAME:
            v.append(f"{md}: name exceeds {MAX_NAME} chars")
        if not NAME_RE.match(name):
            v.append(f"{md}: name {name!r} violates naming rules")
        elif kind == "procedure" and name.split("-", 1)[0] not in VERBS:
            v.append(f"{md}: name {name!r} starts with {name.split('-', 1)[0]!r}, which is not in the "
                     f"closed verb set {', '.join(VERBS)} - a skill name is verb-noun, and the verb is "
                     f"closed so that adding one costs an edit to the table in "
                     f"references/frontmatter-and-structure.md instead of arriving unnoticed")
        if name != skill_dir.name:
            v.append(f"{md}: name {name!r} != directory name {skill_dir.name!r}")
    if not desc:
        v.append(f"{md}: missing description")
    if len(desc) > MAX_DESC:
        v.append(f"{md}: description exceeds {MAX_DESC} chars")
    if not cat:
        v.append(f"{md}: missing metadata.category - one of {sorted(CATEGORIES)}")
    elif cat not in CATEGORIES:
        v.append(f"{md}: metadata.category {cat!r} not in {sorted(CATEGORIES)}")
    if skills_root and cat:
        actual = skill_dir.parent.relative_to(skills_root).parts[0] if len(skill_dir.parent.relative_to(skills_root).parts) else ""
        if actual and actual != cat:
            v.append(f"{md}: metadata.category {cat!r} != folder {actual!r}")
    requires = [r.strip() for r in meta.get("requires", "").split(",") if r.strip()]
    for req in requires:
        if req not in all_names:
            v.append(f"{md}: requires unknown skill {req!r}")
        elif req == name:
            v.append(f"{md}: skill requires itself")
    if not meta.get("gates"):
        v.append(f"{md}: no gates - a skill must name at least one machine check to claim done")
    bound_mod = meta.get("module", "")
    if bound_mod:
        if cat.startswith("dev-"):
            v.append(f"{md}: metadata.module is forbidden on {cat} skills - framework skills (dev-*) "
                     f"cannot bind to an optional module; move the skill to ops-* or domain-*")
        elif not valid_module_path(bound_mod):
            v.append(f"{md}: metadata.module {bound_mod!r} is not a module path - write "
                     f"modules/<m_name>/..., modules/_libraries/l_<name>, "
                     f"modules/_contracts/c_<name>, or modules/_entries/e_<name>.py")
    raw_hooks = meta.get("hooks", "")
    if raw_hooks:
        if cat.startswith("dev-") or kind != "procedure":
            v.append(f"{md}: metadata.hooks is allowed only on ops-procedure and domain-procedure skills, "
                     f"not {cat or 'unknown'}")
        else:
            seen_hooks: set[str] = set()
            for item in [h.strip() for h in raw_hooks.split(",") if h.strip()]:
                if item not in HOOKS:
                    v.append(f"{md}: unknown metadata.hooks stage {item!r} - closed set is {', '.join(HOOKS)}")
                elif item in seen_hooks:
                    v.append(f"{md}: duplicate metadata.hooks stage {item!r}")
                else:
                    seen_hooks.add(item)
    body = text.split("---", 2)[-1] if text.count("---") >= 2 else ""
    for other, other_dir in sorted(all_names.items()):
        if other == name or other in requires or not other_dir.parent.name.endswith("-pattern"):
            continue
        if links_to(body, other):
            continue
        for line in bare_mentions(body, other):
            v.append(f"{md}: body line {line} names pattern skill {other!r} without listing it in "
                     f"requires or linking to it - after a rename nothing would point at that sentence")
    if kind == "pattern":
        if not meta.get("applies-to"):
            v.append(f"{md}: pattern skill has no metadata.applies-to - the path glob where it binds")
        if desc and not re.match(r"^[^.?!]*\?", desc):
            v.append(f"{md}: pattern skill description must open with the question it answers, "
                     f"ending in '?' - the registry shows that sentence as what the pattern answers")
        required = PATTERN_SECTIONS
    else:
        if meta.get("applies-to"):
            v.append(f"{md}: metadata.applies-to belongs to pattern skills only")
        required = ("## When", "## DONE means")
    for section in required:
        if section not in body:
            v.append(f"{md}: body missing '{section}' section")
    if len(body.splitlines()) > MAX_BODY_LINES:
        v.append(f"{md}: body exceeds {MAX_BODY_LINES} lines - move depth to references/")
    for n, ph in leftover_placeholders(text):
        v.append(f"{md}:{n}: template placeholder {ph} left in - replace it with the real content")
    return v


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    target = Path(argv[1]).resolve()
    if not target.exists():
        print(f"error: {target} does not exist")
        return 2
    if (target / "SKILL.md").is_file():
        skill_dirs = [target / "SKILL.md"]
        skills_root = None
        # The skill is checked alone, but the names it requires or mentions
        # live beside it in the tree.
        name_dirs = sorted(p for p in target.parent.parent.glob("*/*/SKILL.md") if p.is_file())
    else:
        skill_dirs = sorted(p for p in target.glob("*/*/SKILL.md") if p.is_file())
        skills_root = target
        flat = sorted(p for p in target.glob("*/SKILL.md") if p.is_file())
        if flat:
            print(f"note: skills at top level (no category folder): {[str(p.parent.name) for p in flat]}")
        name_dirs = skill_dirs
    if not skill_dirs:
        print("no skills found (expected <category>/<name>/SKILL.md)")
        return 0
    all_names: dict[str, Path] = {}
    for sf in name_dirs or skill_dirs:
        try:
            keys, ok, _ = parse_frontmatter((sf.parent / "SKILL.md").read_text(encoding="utf-8"))
        except OSError:
            continue
        if ok and keys.get("name"):
            all_names.setdefault(str(keys["name"]), sf.parent)
    violations: list[str] = []
    for sf in skill_dirs:
        violations += check_skill_dir(sf.parent, skills_root, all_names)
    for line in violations:
        print("FAIL " + line)
    print(f"checked {len(skill_dirs)} skill(s), {len(violations)} violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
