#!/usr/bin/env python3
"""check_worker_file.py - the gate of the worker-file-format pattern skill.

A worker file is the file WORKER.md in a folder under the machine folder's
`workers/`: what the runs on this machine have shown about one way of reaching
one model endpoint. It is read by every project on the machine, so it opens
with the facts that are the same in all of them - `# Worker: <name>`,
`Endpoint: <name>`, `Called: <one line>`, one `Stamp: <four parts>` line for
each configuration its entries were confirmed on, and `Probed: <date>, by run
<id>` - then a `## Standing instructions` section, then the three class
sections. Each entry is a `### ` heading with `Evidence:`, `Lead action:` and
`Last confirmed:` lines under it. The gate checks the shape a script can see;
reading a count and deciding whether it is big enough to lean on is the main
agent's job.

The one argument is the path of a machine folder: the folder that holds
`models.toml` and the `workers` folder - `~/.config/adhd` on this machine. The
gate checks every `WORKER.md` in a folder directly under that `workers` folder,
and reads nothing outside the folder it is given. A path that does not exist
prints one WARN line and exits 0: a machine may serve no endpoint at all, and a
project has no worker folder of its own to keep.

FAIL labels:
  worker-name-missing no `# Worker: <name>` title line. Name the worker the file
                      is about; a file nobody can name is a file nobody can find.
  endpoint-missing    no `Endpoint: <name>` line. Write the name of the table in
                      the machine folder's `models.toml` that this worker
                      reaches, in the order the opening lines are written.
  called-missing      no `Called: <one line>` line. Write the one line that says
                      how to call it - a harness-defined worker by its name.
  stamp-incomplete    no `Stamp:` line, fewer than the four parts model, tools,
                      boundary, gets, a part with no value, a part that is a
                      template placeholder, a part whose value is neither a
                      value nor the words `as the harness defines, unchecked`,
                      or all four parts written with those words. Write all four
                      parts of every stamp, copied from what the run was sent
                      with; the model part is a fact the endpoint's table states.
  stamp-twice         two `Stamp:` lines say the same thing. One configuration
                      is one line; a second copy of it tells the next dispatch
                      nothing the first did not.
  probe-missing       no `Probed:` line, or one without a `YYYY-MM-DD` date and
                      `by run <id>`. Run a probe task and write its date and run
                      id, naming the transcript where no run id exists. A worker
                      opened and never run writes `Probed: not yet` and is clean.
  endpoint-unknown    the name on the `Endpoint:` line is not a table of the
                      `models.toml` in this folder. Name a table that exists, or
                      write it; a worker that reaches no endpoint cannot be
                      reached from the machine's list.
  standing-missing    no `## Standing instructions` section, or one with no text
                      under it. Write the text sent before every task, or say in
                      one line that none is sent.
  shared-left         a `Shared:` line is left in the file. The worker file is
                      the machine's single copy: delete the line, and move any
                      entries it pointed at into this file.
  section-silent      a class section with no `### ` entry and no line starting
                      `Unknown.` Write `Unknown. No run has shown it yet.`, or
                      file the entry the runs already earned.
  entry-evidence      an entry with no `Evidence:` line of the form `<k> of <n>
                      runs; conditions: <text>; runs: <ids>`. Count the runs,
                      including the ones that passed.
  entry-action        an entry with no `Lead action:` line with text. Write what
                      the main agent does differently; an entry without one is
                      not filed.
  entry-confirmed     an entry with no `Last confirmed:` line holding a
                      `YYYY-MM-DD` date and a `run <id>`. Write when it was last
                      seen to hold.
  section-name        a `## ` section with a name outside the four the pattern
                      fixes. Move the entries into the class section the remedy
                      puts them in, or into Standing instructions.
  workers-missing     the folder given holds no `workers` folder. The argument
                      of this gate is a machine folder - the folder holding
                      `workers` and `models.toml`, `~/.config/adhd` on this
                      machine - not a project folder and not a worker folder.
                      Create the `workers` folder, and the worker folder under
                      it, as the author-delegate procedure writes them.

WARN lines, which never fail a run:
  endpoint-tables-missing  this folder holds no `models.toml`, so no endpoint
                      name is checked here; the models-format gate owns that
                      file, and a machine folder is allowed to carry none yet.
  endpoint-tables-unreadable  the `models.toml` here cannot be read, so no
                      endpoint name is checked; the models-format gate reads it.

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_worker_file.py <path-to-a-machine-folder>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

WORKERS_FOLDER = "workers"
MODELS_FILE = "models.toml"
DEFAULT_MACHINE_FOLDER = (Path.home() / ".config" / "adhd").as_posix()

STAMP_KEYS = ("model", "tools", "boundary", "gets")
HARNESS_OWNED = "as the harness defines, unchecked"
PROBED_NOT_YET = "not yet"
CLASS_SECTIONS = (
    "## What it can do",
    "## What it must be told",
    "## What must not be trusted alone",
)
STANDING = "## Standing instructions"
ALLOWED_SECTIONS = (STANDING,) + CLASS_SECTIONS

DATE_RE = r"\d{4}-\d{2}-\d{2}"
HEADING = re.compile(r"^#{1,6} ")
WORKER_TITLE = re.compile(r"^#\s+Worker:\s*\S")
ENDPOINT_LINE = re.compile(r"^Endpoint:\s*(.*)$")
CALLED_LINE = re.compile(r"^Called:\s*(.*)$")
STAMP_LINE = re.compile(r"^Stamp:\s*(.*)$")
PROBED_LINE = re.compile(r"^Probed:\s*(.*)$")
SHARED_LINE = re.compile(r"^Shared:")
RUN_REF = re.compile(r"\brun\s+\S+")
EVIDENCE_LINE = re.compile(
    r"^Evidence:\s*(\d+)\s+of\s+(\d+)\s+runs\s*;\s*conditions:\s*(\S[^\n]*?)\s*;"
    r"\s*runs:\s*(\S[^\n]*?)\s*$")
LEAD_ACTION = re.compile(r"^Lead action:\s*(.*)$")
LAST_CONFIRMED = re.compile(r"^Last confirmed:\s*(.*)$")
PLACEHOLDER = re.compile(r"__[^_\n][^_\n]*__")
UNKNOWN = re.compile(r"^Unknown\.")
BACKTICK = re.compile(r"`([^`]*)`")
TOML_TABLE = re.compile(r"^\[([^\[\]]+)\]$")
MODEL_KEY = "model_name"

NOTES: list[str] = []  # warnings, printed after the FAIL lines and never counted

MISSING_LABELS = {"Endpoint": "endpoint", "Called": "called", "Probed": "probe"}
MISSING_HINTS = {
    "Endpoint": "write the name of the table in the machine folder's models.toml that this "
                "worker reaches; the file's whole point is which endpoint it reaches",
    "Called": "write the one line that says how to call it - a harness-defined worker is named, "
              "not described",
    "Probed": "write the date of the probe and its run id, `not yet` for a worker no run has "
              "tested",
}


def name_key(value: str) -> str:
    """An endpoint name as the key of the table that states it: the name with
    its code-span backticks and its surrounding quotes off, in lower case. The
    same name written two ways is one endpoint, so the comparison is made on
    this key and never on the raw text."""
    return BACKTICK.sub(r"\1", value).strip().strip("\"'").strip().lower()


def strip_comment(line: str) -> str:
    """A TOML line with its trailing comment cut off. A `#` inside a quoted
    string is part of the string, so the cut is made at the first `#` that sits
    outside quotes."""
    out: list[str] = []
    quote = ""
    for char in line:
        if quote:
            out.append(char)
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
            out.append(char)
        elif char == "#":
            break
        else:
            out.append(char)
    return "".join(out)


def tables_of(text: str) -> dict[str, dict[str, str]]:
    """The tables a `models.toml` declares, each with the values written under
    its header. Only what the endpoint check needs is read: the name of each
    table, and the value of each `key = value` line under it. The syntax of the
    file is the models-format gate's to judge, so a line that is not a table
    header and not a `key = value` pair is skipped, never reported. A key
    outside any table belongs to no endpoint and is dropped."""
    out: dict[str, dict[str, str]] = {}
    current = ""
    for raw in text.splitlines():
        line = strip_comment(raw).strip()
        if not line:
            continue
        head = TOML_TABLE.match(line)
        if head:
            current = name_key(head.group(1))
            out.setdefault(current, {})
            continue
        if not current:
            continue
        key, sep, value = line.partition("=")
        if not sep:
            continue
        out[current].setdefault(name_key(key), value.strip().strip("\"'"))
    return out


def opening_lines(lines: list[str]) -> list[tuple[int, str]]:
    """The (line number, text) of the file's opening block: the lines from the
    first non-blank line up to the first blank one. The lines the pattern fixes
    sit there, and a value written further down the file is not the header a
    reader meets first."""
    out: list[tuple[int, str]] = []
    for n, raw in enumerate(lines, 1):
        if not out:
            if raw.strip():
                out.append((n, raw.strip()))
            continue
        if not raw.strip():
            break
        out.append((n, raw.strip()))
    return out


def heading_lines(lines: list[str]) -> list[tuple[int, str]]:
    """(line number, heading text) for every ATX heading found outside fenced
    code blocks. A line inside a fence that opens with a hash is a shell
    comment, not a heading, so fence tracking matters here."""
    out: list[tuple[int, str]] = []
    fenced = False
    for n, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if HEADING.match(raw):
            out.append((n, raw.strip()))
    return out


def fenced_lines(lines: list[str]) -> set[int]:
    """The 1-based numbers of the lines sitting inside a fenced code block, the
    fence lines included. A worker file quotes a command, not a copy of its own
    opening lines, so a line inside a fence is not the file stating a fact about
    itself - the `Shared:` line of a quoted example is not a Shared line."""
    inside: set[int] = set()
    fenced = False
    for n, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            inside.add(n)
            continue
        if fenced:
            inside.add(n)
    return inside


def section_end(start: int, headings: list[tuple[int, str]], total: int) -> int:
    """Line index where the section whose heading sits at `start` (0-based)
    ends: the next `## ` heading, so a class section keeps the `### ` entries
    nested under it. The file's `# ` title sits before every section, so the
    rule needs no special case for the first one."""
    end = total
    for n, head in headings:
        if n - 1 > start and head.startswith("## "):
            end = n - 1
            break
    return end


def check_stamp(value: str, findings: list[str], where: str, facts: str) -> None:
    harness: list[str] = []
    if not value:
        findings.append(f"FAIL stamp-incomplete {where}: the `Stamp:` line names nothing - write "
                        f"the four parts model, tools, boundary and gets as `key = value` "
                        f"separated by ';'")
        return
    parts = [part.strip() for part in value.split(";") if part.strip()]
    found: dict[str, str] = {}
    for part in parts:
        key, sep, rest = part.partition("=")
        key = key.strip()
        if not sep:
            findings.append(f"FAIL stamp-incomplete {where}: {part!r} is not `key = value` - each "
                            f"of the four parts names its key, then '=', then its value")
            continue
        if key not in STAMP_KEYS:
            findings.append(f"FAIL stamp-incomplete {where}: {key!r} is not a stamp key - the four "
                            f"are model, tools, boundary and gets; a fifth question belongs in an "
                            f"entry, not the stamp")
            continue
        if key in found:
            findings.append(f"FAIL stamp-incomplete {where}: {key!r} appears twice - write each "
                            f"stamp key once")
            continue
        value_text = rest.strip()
        if not value_text:
            findings.append(f"FAIL stamp-incomplete {where}: {key!r} has no value - write what "
                            f"the run was sent with, copied from the machine's own files")
            continue
        if PLACEHOLDER.search(value_text):
            findings.append(f"FAIL stamp-incomplete {where}: {key!r} still holds the template "
                            f"placeholder - write the real value for this configuration")
            continue
        if value_text.lower() == HARNESS_OWNED.lower():
            harness.append(key)
        found[key] = value_text
    if len(harness) == len(STAMP_KEYS) and facts:
        findings.append(f"FAIL stamp-incomplete {where}: all four stamp parts are written "
                        f"`{HARNESS_OWNED}` - a stamp that records nothing can be compared with "
                        f"no next dispatch, which is what a stamp exists for; the model an "
                        f"endpoint serves is a fact the machine's `models.toml` states in the "
                        f"table the worker points at, so write the model that table names and "
                        f"leave that wording to the parts the harness owns")
    for key in STAMP_KEYS:
        if key not in found:
            findings.append(f"FAIL stamp-incomplete {where}: the stamp has no {key!r} part - a "
                            f"stamp with a hole cannot be compared with the next dispatch, which "
                            f"is what it exists for")


def check_probed(value: str, findings: list[str], where: str) -> None:
    if not value:
        findings.append(f"FAIL probe-missing {where}: the `Probed:` line names nothing - write the "
                        f"date of the probe and its run id, `not yet` for a worker no run has "
                        f"tested")
        return
    if value.strip().lower() == PROBED_NOT_YET:
        return
    missing = []
    if not re.search(DATE_RE, value):
        missing.append("a date written YYYY-MM-DD")
    if not RUN_REF.search(value):
        missing.append("the words `by run` followed by a run id")
    if missing:
        findings.append(f"FAIL probe-missing {where}: the `Probed:` line lacks {' and '.join(missing)} "
                        f"- write the date of the probe and the run id, naming the transcript file "
                        f"where the harness has no run id, or `not yet` when no run has tested it")


def check_entries(lines: list[str], start: int, end: int, section: str, heading_line: int,
                  findings: list[str], rel: str) -> None:
    """Every `### ` heading inside [start, end) is an entry; check its three lines."""
    entry_heads = [n for n, head in enumerate(lines[start:end], start) if head.startswith("### ")]
    if not entry_heads:
        declared = any(UNKNOWN.match(lines[n]) for n in range(start, end))
        if not declared:
            findings.append(f"FAIL section-silent {rel}:{heading_line}: `{section}` holds no entry "
                            f"and says nothing - write `Unknown. No run has shown it yet.` on its "
                            f"own line, or file the entry the runs already earned")
        return
    heads = sorted(entry_heads)
    for index, head in enumerate(heads):
        stop = heads[index + 1] if index + 1 < len(heads) else end
        title = lines[head].strip()
        where = f"{rel}:{head + 1}"
        body = lines[head + 1:stop]
        evidence = [ln for ln in body if ln.startswith("Evidence:")]
        action = [ln for ln in body if LEAD_ACTION.match(ln.strip())]
        confirmed = [ln for ln in body if LAST_CONFIRMED.match(ln.strip())]
        if not evidence:
            findings.append(f"FAIL entry-evidence {where}: entry {title!r} has no `Evidence:` line "
                            f"- write `<k> of <n> runs; conditions: <when it held>; runs: <ids>`, "
                            f"counting the runs that passed")
        elif not EVIDENCE_LINE.match(evidence[0].strip()):
            findings.append(f"FAIL entry-evidence {where}: `Evidence:` in entry {title!r} is not "
                            f"`<k> of <n> runs; conditions: <text>; runs: <ids>` - state the count, "
                            f"the conditions it held under, and the run ids it rests on")
        if not action:
            findings.append(f"FAIL entry-action {where}: entry {title!r} has no `Lead action:` line "
                            f"- write what the main agent does differently because of the claim; "
                            f"an entry without one is a prejudice, not an entry")
        elif not LEAD_ACTION.match(action[0].strip()).group(1).strip():
            findings.append(f"FAIL entry-action {where}: `Lead action:` in entry {title!r} is empty "
                            f"- write the action in one line, or do not file the entry")
        if not confirmed:
            findings.append(f"FAIL entry-confirmed {where}: entry {title!r} has no `Last confirmed:` "
                            f"line - write the date it was last seen to hold and the run id that "
                            f"showed it")
        else:
            value = LAST_CONFIRMED.match(confirmed[0].strip()).group(1)
            gaps = []
            if not re.search(DATE_RE, value):
                gaps.append("a date written YYYY-MM-DD")
            if not RUN_REF.search(value):
                gaps.append("a run id after the word `run`")
            if gaps:
                findings.append(f"FAIL entry-confirmed {where}: `Last confirmed:` in entry {title!r} "
                                f"lacks {' and '.join(gaps)} - name the transcript file where the "
                                f"harness has no run id")


def check_worker_file(path: Path, findings: list[str], tables: dict[str, dict[str, str]] | None,
                      models: Path) -> None:
    rel = path.as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        findings.append(f"FAIL worker-name-missing {rel}:1: the file cannot be read ({error}) - "
                        f"make it readable UTF-8 text, or remove it from the worker folder")
        return
    lines = text.splitlines()
    opening = opening_lines(lines)
    where = f"{rel}:1" if not opening else f"{rel}:{opening[0][0]}"
    fenced = fenced_lines(lines)

    title = opening[0][1] if opening else ""
    if not WORKER_TITLE.match(title):
        findings.append(f"FAIL worker-name-missing {where}: the file opens with {title!r}, not "
                        f"`# Worker: <name>` - the name is the first thing a reader needs, and "
                        f"the worker file is the only place it is written")

    fields: dict[str, tuple[int, str]] = {}
    stamps: list[tuple[int, str]] = []
    for n, raw in opening:
        stamp = STAMP_LINE.match(raw)
        if stamp:
            # One line for each configuration the entries were confirmed on, so
            # the stamp is a list here and a single value nowhere else.
            stamps.append((n, stamp.group(1).strip()))
            continue
        for label, pattern in (("Endpoint", ENDPOINT_LINE), ("Called", CALLED_LINE),
                               ("Probed", PROBED_LINE)):
            if label in fields:
                continue
            match = pattern.match(raw)
            if not match:
                continue
            value = match.group(1).strip()
            # The first non-blank line is the title: a title line whose value
            # is empty names no worker, and the line the pattern fixes is there.
            if n == 1 and not value:
                continue
            fields[label] = (n, value)

    for n, raw in enumerate(lines, 1):
        if n in fenced:
            continue
        if SHARED_LINE.match(raw.strip()):
            findings.append(f"FAIL shared-left {rel}:{n}: a `Shared:` line is left in the file - "
                            f"the worker file on the machine is the one copy of these entries, so "
                            f"delete the line; anything it pointed at belongs in this file")

    for label in ("Endpoint", "Called", "Probed"):
        hint = MISSING_HINTS[label]
        if label not in fields:
            findings.append(f"FAIL {MISSING_LABELS[label]}-missing {where}: no `{label}:` line in "
                            f"the opening lines - {hint}; the opening lines the pattern fixes are "
                            f"the first thing in the file")
        elif not fields[label][1]:
            findings.append(f"FAIL {label.lower()}-missing {rel}:{fields[label][0]}: the "
                            f"`{label}:` line names nothing - {hint}")

    facts = stamp_facts(tables, fields.get("Endpoint", ("", ""))[1])
    if not stamps:
        findings.append(f"FAIL stamp-incomplete {where}: no `Stamp:` line in the opening lines - "
                        f"write the four parts model, tools, boundary and gets as `key = value`, "
                        f"one line for each configuration the entries were confirmed on")
    # A second line writing the four parts a line above already wrote says once
    # what one line has said; a second line saying something else is a second
    # configuration, and the entries are confirmed on both.
    seen: dict[str, int] = {}
    for n, value in stamps:
        check_stamp(value, findings, f"{rel}:{n}", facts)
        key = ";".join(part.strip().lower() for part in value.split(";"))
        if key in seen:
            findings.append(f"FAIL stamp-twice {rel}:{n}: the `Stamp:` line repeats the stamp "
                            f"written at line {seen[key]} - one configuration is one line, so "
                            f"delete the copy; a configuration that differs is written with its "
                            f"own four parts")
            continue
        seen[key] = n

    if tables is not None and "Endpoint" in fields and fields["Endpoint"][1]:
        key = name_key(fields["Endpoint"][1])
        if key and key not in tables:
            findings.append(f"FAIL endpoint-unknown {rel}:{fields['Endpoint'][0]}: "
                            f"{fields['Endpoint'][1]!r} is not a table of {models.as_posix()} - "
                            f"name the endpoint this worker reaches, or write its table; a worker "
                            f"that reaches no endpoint cannot be reached from the machine's list")

    if "Probed" in fields:
        check_probed(fields["Probed"][1], findings, f"{rel}:{fields['Probed'][0]}")

    headings = heading_lines(lines)
    sections: dict[str, int] = {}
    for n, head in headings:
        if head.startswith("## "):
            sections.setdefault(head, n)
    for head, n in sorted(sections.items()):
        if head not in ALLOWED_SECTIONS:
            findings.append(f"FAIL section-name {rel}:{n}: `{head}` is not one of the four "
                            f"section names the pattern fixes - move its entries into the class "
                            f"section its remedy belongs to, the standing instructions, or an "
                            f"entry under one of them")

    for head in (STANDING,) + CLASS_SECTIONS:
        if head not in sections:
            findings.append(f"FAIL section-name {where}: no `{head}` section - the four section "
                            f"names are fixed, so write the heading and fill it")
            continue
        start = sections[head] - 1
        end = section_end(start, headings, len(lines))
        if head == STANDING:
            if not any(raw.strip() for raw in lines[start + 1:end]):
                findings.append(f"FAIL standing-missing {rel}:{sections[head]}: "
                                f"`{STANDING}` has no text under it - write the text sent before "
                                f"every task, or say in one line that none is sent")
            continue
        check_entries(lines, start + 1, end, head, sections[head], findings, rel)


def stamp_facts(tables: dict[str, dict[str, str]] | None, endpoint: str) -> str:
    """The model name the machine's `models.toml` states for the endpoint a
    worker names - the fact a stamp's model part is written from. An empty
    string means the fact is not stated here: no file, no such table, no
    `model_name` in it. A fact the machine's file does not state is not a fact
    to check a worker's stamp against."""
    if not tables:
        return ""
    return tables.get(name_key(endpoint), {}).get(MODEL_KEY, "")


def machine_targets(root: Path) -> list[Path]:
    """The worker files of one machine: every `WORKER.md` in a folder directly
    under its `workers` folder. A file sitting in `workers` itself names no
    worker, and a folder under `workers` that holds no `WORKER.md` is a worker
    no run has filed anything about."""
    workers = root / WORKERS_FOLDER
    if not workers.is_dir():
        return []
    return sorted(path for path in workers.glob("*/WORKER.md") if path.is_file())


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    root = Path(argv[1])
    if not root.exists():
        print(f"WARN machine-folder-missing {root}: no such folder - a machine that serves no "
              f"endpoint holds no worker folder, and a project has no worker folder of its own; "
              f"the machine folder is {DEFAULT_MACHINE_FOLDER}")
        return 0
    findings: list[str] = []
    models = root / MODELS_FILE
    tables: dict[str, dict[str, str]] | None = None
    if models.is_file():
        try:
            tables = tables_of(models.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as error:
            NOTES.append(f"WARN endpoint-tables-unreadable {models.as_posix()}: the machine's "
                         f"endpoint tables cannot be read ({error}), so no `Endpoint:` name is "
                         f"checked here - the models-format gate reads this file and reports what "
                         f"is wrong with it")
    else:
        NOTES.append(f"WARN endpoint-tables-missing {models.as_posix()}: this machine folder holds "
                     f"no {MODELS_FILE}, so the names on the `Endpoint:` lines are not checked "
                     f"here - the models-format gate owns that file")

    workers = root / WORKERS_FOLDER
    if not workers.is_dir():
        findings.append(f"FAIL workers-missing {root.as_posix()}: no `{WORKERS_FOLDER}` folder here "
                        f"- the argument of this gate is a machine folder, the folder that holds "
                        f"`{WORKERS_FOLDER}` and `{MODELS_FILE}`, which on this machine is "
                        f"{DEFAULT_MACHINE_FOLDER}; create the `{WORKERS_FOLDER}` folder and the "
                        f"worker folder under it, as the author-delegate procedure writes them")
    targets = machine_targets(root)
    for path in targets:
        check_worker_file(path, findings, tables, models)

    for line in findings:
        print(line)
    for line in NOTES:
        print(line)
    print(f"check_worker_file: checked {len(targets)} worker file(s), {len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
