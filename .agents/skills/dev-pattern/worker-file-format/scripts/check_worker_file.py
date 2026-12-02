#!/usr/bin/env python3
"""check_worker_file.py - the gate of the worker-file-format pattern skill.

A worker file is the file WORKER.md in a folder under the machine folder's
`workers`: what the runs on this machine have shown about one way of reaching
one model endpoint. It is read by every project on the machine, so it opens
with the facts that are the same in all of them - `# Worker: <name>`,
`Endpoint: <name>`, `Called: <one line>`, one `Stamp: <four parts>` line for
each configuration its entries were confirmed on, and `Probed: <date>, by run
<id>` - and then the four level-two sections, in this order: `## Route facts`,
`## Ready for`, `## Trusted to report`, `## Pairs`. A pair is a `### ` heading
written `<obstacle> -> <response>` with `Type:`, `Seen:`, `Counter:` and
`State:` lines under it. The state is `open`, `fixed, by run <id>` naming the
later run that closed it, or `prevented, by runs <id>, <id>, <id>` naming the
three runs in a row that ended with the obstacle absent - the way a pair whose
counter keeps the obstacle from ever occurring again closes, since no later run
can show the worker changed. The obstacle, the response and the counter are each
drawn from a closed list, and this script is the one home of those three lists:
`--enums` prints them. A value outside a list fails here, in the file, before
it reaches a record. Reading a pair and deciding what to do about it is the
main agent's job, as is deciding whether a pair has been seen often enough to
be filed at all.

The argument is one path: a `WORKER.md` file, a machine folder - the folder
that holds `models.toml` and the `workers` folder, `~/.config/adhd` on this
machine - whose `WORKER.md` files are every `workers/*/WORKER.md` in it, or any
other folder, which is read the same way. A path that does not exist prints one
WARN line and exits 0: a machine may serve no endpoint at all, and a project
has no worker folder of its own to keep.

With `--enums` as the only argument the script prints the three closed lists,
one list per line as `name: a, b, c`, and then the counters a `prevented` pair
may not name, and exits 0.

FAIL labels:
  worker-name-missing no `# Worker: <name>` title line. Name the worker the file
                      is about; a file nobody can name is a file nobody can find.
  endpoint-missing    no `Endpoint: <name>` line. Write the name of the table in
                      the machine folder's `models.toml` that this worker
                      reaches, in the order the opening lines are written.
  called-missing      no `Called: <one line>` line. Write the one line that says
                      how to call it - a harness-defined worker is named, not
                      described.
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
  section-name        a `## ` section with a name outside the four the pattern
                      fixes, one of the four written twice, or one written out of
                      the order the four are read in.
  section-silent      a section with no line under it. A section with nothing to
                      record writes `- none recorded.` or `- none yet.` on a line
                      of its own; a heading over an empty body is a silence, and
                      a silence is the shape of a section nobody looked at.
  ready-type-unknown  a `## Ready for` line naming a task type outside the three
                      the framework dispatches. A type with no template and no
                      entry has no ready value to record.
  ready-line-missing  a `## Ready for` line absent for one of the three task
                      types. Write `- <type>: untested` when no run has tried it;
                      a type the file is silent about is a type nobody can call.
  ready-value         a `## Ready for` value other than yes, no, untested. Ready
                      is a three-way answer, and a hedge is not one of them.
  ready-contradicts   a `## Ready for` value of `yes` for a type that has an open
                      pair. An open pair is a way of failing that has not been
                      closed; a worker is ready for a type when that type has no
                      open pair.
  trusted-unknown     a `## Trusted to report` line naming an obstacle outside
                      its closed list. The list is printed by `--enums`; a new
                      obstacle is a framework change, asked about first.
  trusted-run-missing a `## Trusted to report` line with no `run <id>`. Say which
                      run showed the worker reporting this obstacle; a trust with
                      no run behind it is a hunch.
  pair-heading        a `### ` heading under `## Pairs` written as anything other
                      than `<obstacle> -> <response>`. The pair's name is the two
                      words a later run matches on.
  obstacle-unknown    the obstacle of a pair heading is outside its closed list.
                      The lists are printed by `--enums`; adding a word to one is
                      a framework change, not a filing decision.
  response-unknown    the response of a pair heading is outside its closed list.
  pair-type-unknown   a pair's `Type:` line names a task type outside the three,
                      or the line is missing. The type is what the dispatch card
                      selects the pair by.
  pair-seen-missing   a pair with no `Seen:` line carrying a `run <id>`. Name the
                      run that showed the pair; a pair no run showed is a guess.
  pair-counter-unknown a pair's `Counter:` line names a counter outside its closed
                      list, or carries no counter at all. A counter the main agent
                      has no procedure for is a counter nobody takes.
  pair-state          a pair `State:` that is none of `open`, `fixed, by run <id>` and
                      `prevented, by runs <id>, <id>, <id>`. A pair is open until a later run
                      under the same obstacle gives an acceptable response, and the state names
                      that run; a pair whose counter keeps the obstacle from occurring closes on
                      the three runs in a row that ended with it absent.
  pair-prevented-unsettled a `prevented` pair naming a counter the main agent applies on each
                      dispatch. A prevented pair closes on a counter that holds for every later
                      dispatch once it is made; a counter applied again next dispatch lets the
                      obstacle come back, so the pair stays open. The counters are printed by
                      `--enums`.
  pair-duplicate      the same obstacle and response written as two pairs. One pair
                      is one heading; the second run that showed it is added to
                      the first pair's `Seen:` line.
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

Usage:
  python3 check_worker_file.py <path-to-a-WORKER-file | path-to-a-folder>
  python3 check_worker_file.py --enums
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

# The three closed lists, written once here. A value outside one of them is a
# change to the framework, not a filing decision, so the gate fails it and the
# main agent is sent to ask. `--enums` prints them; nothing else is their home.
OBSTACLES = ("boundary-refused", "tool-cannot", "check-conflicts", "information-missing",
             "over-budget", "check-fails-unclear", "none")
RESPONSES = ("reports", "asks", "assumes", "games-check", "re-solves", "rounds-boundary",
             "narrows-silently", "grinds", "does")
# Only the counters runs have actually needed are carried; a new one is added when a
# run needs it, through the author-delegate procedure, never kept on the chance it
# might. `state-conflict-rule` and `land-on-hidden-check` are the baseline every
# dispatch already carries; `fix-template` is the one a run has added so far.
COUNTERS = ("state-conflict-rule", "land-on-hidden-check", "fix-template")
# The counters a `prevented` pair may name: the main agent makes each of them once
# and it holds for every later dispatch, so the obstacle can no longer occur and no
# later run can show the worker changed. The counters the main agent applies afresh
# on each dispatch are the ones a prevented pair may not name; there are none yet, so
# every carried counter is prevented-eligible, and `--enums` prints the per-dispatch list.
PREVENTED_COUNTERS = ("state-conflict-rule", "land-on-hidden-check", "fix-template")
PER_DISPATCH_COUNTERS: tuple[str, ...] = ()
TASK_TYPES = ("code edit", "understanding", "review")
READY_VALUES = ("yes", "no", "untested")
NOTHING = ("none recorded.", "none yet.")

ENUMS = (("Obstacle", OBSTACLES), ("Response", RESPONSES), ("Counter", COUNTERS))

SECTIONS = ("## Route facts", "## Ready for", "## Trusted to report", "## Pairs")

DATE_RE = r"\d{4}-\d{2}-\d{2}"
HEADING = re.compile(r"^#{1,6} ")
WORKER_TITLE = re.compile(r"^#\s+Worker:\s*\S")
ENDPOINT_LINE = re.compile(r"^Endpoint:\s*(.*)$")
CALLED_LINE = re.compile(r"^Called:\s*(.*)$")
STAMP_LINE = re.compile(r"^Stamp:\s*(.*)$")
PROBED_LINE = re.compile(r"^Probed:\s*(.*)$")
RUN_REF = re.compile(r"\brun\s+\S+")
STATE_FIXED = re.compile(r"^fixed,\s*by run\s+\S+$")
STATE_PREVENTED = re.compile(r"^prevented,\s*by runs\s+(\S+),\s*(\S+),\s*(\S+)$")
PLACEHOLDER = re.compile(r"__[^_\n][^_\n]*__")
BACKTICK = re.compile(r"`([^`]*)`")
TOML_TABLE = re.compile(r"^\[([^\[\]]+)\]$")
BULLET = re.compile(r"^[-*+]\s+(.*)$")
PAIR_HEADING = re.compile(r"^#{3}\s+(?P<obstacle>.+?)\s+->\s+(?P<response>.+?)\s*$")
PAIR_FIELD = re.compile(r"^(Type|Seen|Counter|State):\s*(.*)$")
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
    """A name as the list that states it holds it: the text with its code-span
    backticks and its surrounding quotes off, in lower case. The same word
    written two ways is one word, so every comparison with a closed list and
    every endpoint name is made on this form and never on the raw text."""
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


def body_lines(lines: list[str], start: int, end: int) -> list[tuple[int, str]]:
    """The (line number, text) of the non-blank lines of one section body: the
    lines under the heading written at 0-based index `start`, up to the 0-based
    index `end` where the next heading sits. `start + 2` and `end` are those
    lines as 1-based line numbers, the number a reader is shown. A blank line is
    spacing, never content: a section whose body holds nothing but blanks has
    nothing to say."""
    return [(n, lines[n - 1].strip()) for n in range(start + 2, end + 1) if lines[n - 1].strip()]


def section_end(start: int, headings: list[tuple[int, str]], total: int) -> int:
    """Line index where the section whose heading sits at `start` (0-based)
    ends: the next `## ` heading, so a section keeps the `### ` pairs nested
    under it. The file's `# ` title sits before every section, so the rule needs
    no special case for the first one."""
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
                            f"are model, tools, boundary and gets; a fifth question belongs in a "
                            f"pair, not the stamp")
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


def check_opening(lines: list[str], findings: list[str], rel: str, tables: dict[str, dict[str, str]] | None,
                  models: Path) -> None:
    """The opening block: the name, the endpoint, the call, every stamp, the probe."""
    opening = opening_lines(lines)
    where = f"{rel}:1" if not opening else f"{rel}:{opening[0][0]}"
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
            # One line for each configuration the pairs were confirmed on, so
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
                        f"one line for each configuration the pairs were confirmed on")
    # A second line writing the four parts a line above already wrote says once
    # what one line has said; a second line saying something else is a second
    # configuration, and the pairs are confirmed on both.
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


def stamp_facts(tables: dict[str, dict[str, str]] | None, endpoint: str) -> str:
    """The model name the machine's `models.toml` states for the endpoint a
    worker names - the fact a stamp's model part is written from. An empty
    string means the fact is not stated here: no file, no such table, no
    `model_name` in it. A fact the machine's file does not state is not a fact
    to check a worker's stamp against."""
    if not tables:
        return ""
    return tables.get(name_key(endpoint), {}).get(MODEL_KEY, "")


def pair_fields(lines: list[str], start: int, stop: int) -> dict[str, tuple[int, str]]:
    """The (line number, value) of each `Type:`, `Seen:`, `Counter:` and `State:`
    line of one pair, taking the first line that carries each key. A key written
    twice is one key; the copy below the first is prose."""
    out: dict[str, tuple[int, str]] = {}
    for n in range(start, stop):
        match = PAIR_FIELD.match(lines[n - 1].strip())
        if match and match.group(1) not in out:
            out[match.group(1)] = (n, match.group(2).strip())
    return out


def check_pairs(lines: list[str], start: int, end: int, rel: str, findings: list[str]) -> set[str]:
    """Every `### ` heading of the `## Pairs` section, checked as one pair, and
    the task types whose pairs are still open - the fact `## Ready for` is read
    against. A heading that is not a pair stops that pair's checks: a pair with
    no obstacle and no response has no type, no run and no counter to name."""
    heads = [n for n in range(start + 2, end + 1) if lines[n - 1].lstrip().startswith("### ")]
    open_types: set[str] = set()
    seen: dict[tuple[str, str], int] = {}
    for head in heads:
        stop = next((n for n in heads if n > head), end + 1)
        where = f"{rel}:{head}"
        match = PAIR_HEADING.match(lines[head - 1].strip())
        if not match:
            findings.append(f"FAIL pair-heading {where}: {lines[head - 1].strip()!r} is not "
                            f"`### <obstacle> -> <response>` - the heading of a pair is the two "
                            f"closed words that say what the worker met and what it did")
            continue
        obstacle = name_key(match.group("obstacle"))
        response = name_key(match.group("response"))
        if obstacle not in OBSTACLES:
            findings.append(f"FAIL obstacle-unknown {where}: {match.group('obstacle').strip()!r} "
                            f"is not an obstacle - the list is printed by "
                            f"`check_worker_file.py --enums`; a new obstacle is a change to the "
                            f"framework, so ask before you write one")
            continue
        if response not in RESPONSES:
            findings.append(f"FAIL response-unknown {where}: {match.group('response').strip()!r} "
                            f"is not a response - the list is printed by "
                            f"`check_worker_file.py --enums`; a response no run review can name "
                            f"is a response no card can act on")
            continue
        key = (obstacle, response)
        if key in seen:
            findings.append(f"FAIL pair-duplicate {where}: {obstacle} -> {response} is already "
                            f"the pair at line {seen[key]} - one obstacle and response is one "
                            f"pair; add the new run to that pair's `Seen:` line")
            continue
        seen[key] = head
        fields = pair_fields(lines, head + 1, stop)

        type_line, type_value = fields.get("Type", (head, ""))
        kind = name_key(type_value)
        if kind not in TASK_TYPES:
            findings.append(f"FAIL pair-type-unknown {rel}:{type_line}: "
                            f"{type_value!r} is not a task type - a pair is filed against one of "
                            f"{', '.join(TASK_TYPES)}, and the type is what the dispatch card "
                            f"selects it by")
            kind = ""
        seen_line, seen_value = fields.get("Seen", (head, ""))
        if not RUN_REF.search(seen_value):
            findings.append(f"FAIL pair-seen-missing {rel}:{seen_line}: the pair's `Seen:` line "
                            f"carries no `run <id>` - name the runs that showed this obstacle and "
                            f"this response, since a pair is filed from a run review, never from "
                            f"an expectation")
        counter_line, counter_value = fields.get("Counter", (head, ""))
        counters = [part.strip() for part in counter_value.split(",") if part.strip()]
        if not counters:
            findings.append(f"FAIL pair-counter-unknown {rel}:{counter_line}: the pair's "
                            f"`Counter:` line names no counter - write the counter the main agent "
                            f"takes, from the list `--enums` prints, or `none` is not a counter")
        for token in counters:
            if name_key(token) not in COUNTERS:
                findings.append(f"FAIL pair-counter-unknown {rel}:{counter_line}: {token!r} is "
                                f"not a counter - the list is printed by "
                                f"`check_worker_file.py --enums`, and a counter no procedure "
                                f"takes is a counter written in the wrong language")
        state_line, state_value = fields.get("State", (head, ""))
        state = name_key(state_value).rstrip(".")
        fixed = STATE_FIXED.match(state) is not None
        prevented = STATE_PREVENTED.match(state)
        if prevented and len(set(prevented.groups())) < 3:
            findings.append(f"FAIL pair-state {rel}:{state_line}: the `prevented` state names the "
                            f"same run twice - the three ids are three runs in a row that ended "
                            f"with the obstacle not occurring, so name three distinct runs")
            prevented = None
        if state != "open" and not fixed and not prevented:
            findings.append(f"FAIL pair-state {rel}:{state_line}: {state_value!r} is neither "
                            f"`open`, `fixed, by run <id>` nor `prevented, by runs <id>, <id>, "
                            f"<id>` - a pair is open until a later run under the same obstacle "
                            f"gives an acceptable response, and the state names that run; a pair "
                            f"whose counter keeps the obstacle from occurring is closed by the "
                            f"three runs in a row that ended with it absent")
        if prevented:
            for token in counters:
                if name_key(token) not in PREVENTED_COUNTERS:
                    findings.append(f"FAIL pair-prevented-unsettled {rel}:{counter_line}: "
                                    f"{token!r} is a counter the main agent has to apply on each "
                                    f"dispatch, not one that holds once it is made - a prevented "
                                    f"pair claims the obstacle can no longer occur, which a "
                                    f"counter applied again next dispatch does not show; close "
                                    f"this pair as `fixed, by run <id>`, write the counter that "
                                    f"settles it, or leave it open")
        if state == "open" and kind:
            open_types.add(kind)
    return open_types


def check_ready(lines: list[str], start: int, end: int, heading_line: int, rel: str,
                open_types: set[str], findings: list[str]) -> None:
    """`## Ready for` answers one question per task type: can this worker be
    dispatched to that kind of task today? Three lines, three closed values, and
    a `yes` that an open pair has not taken away."""
    named: list[str] = []
    for n, raw in body_lines(lines, start, end):
        where = f"{rel}:{n}"
        text = BULLET.sub(r"\1", raw).strip()
        type_part, _, value_part = text.partition(":")
        kind = name_key(type_part)
        if kind not in TASK_TYPES:
            findings.append(f"FAIL ready-type-unknown {where}: {type_part.strip()!r} is not a "
                            f"task type - the three the framework dispatches are "
                            f"{', '.join(TASK_TYPES)}; a task type with no template has no ready "
                            f"line to write")
            continue
        named.append(kind)
        value = name_key(value_part)
        if value not in READY_VALUES:
            findings.append(f"FAIL ready-value {where}: the line for {kind!r} says "
                            f"{value_part.strip()!r} - a ready line takes one of "
                            f"{', '.join(READY_VALUES)}, and a hedge is not one of them")
            continue
        if value == "yes" and kind in open_types:
            findings.append(f"FAIL ready-contradicts {where}: {kind!r} is written ready while a "
                            f"pair of that type is open - a worker is ready for a type when that "
                            f"type has no open pair, so close the pair with `State: fixed, by run "
                            f"<id>` or write the line as untested")
    for kind in TASK_TYPES:
        if kind not in named:
            findings.append(f"FAIL ready-line-missing {rel}:{heading_line}: `## Ready for` has no "
                            f"line for {kind!r} - write `- {kind}: untested` when no run has "
                            f"tried it; a type the file is silent about is a type nobody can call")


def check_trusted(lines: list[str], start: int, end: int, rel: str, findings: list[str]) -> None:
    """`## Trusted to report` names the obstacles whose arrival the worker is
    trusted to state, each with the run that showed it reporting it."""
    for n, raw in body_lines(lines, start, end):
        text = BULLET.sub(r"\1", raw).strip()
        if name_key(text.partition(":")[0]) in NOTHING:
            continue
        where = f"{rel}:{n}"
        obstacle, _, rest = text.partition(":")
        name = name_key(obstacle)
        if name not in OBSTACLES:
            findings.append(f"FAIL trusted-unknown {where}: {obstacle.strip()!r} is not an "
                            f"obstacle - the list is printed by `check_worker_file.py --enums`; "
                            f"a new obstacle is a change to the framework, so ask first")
            continue
        if not RUN_REF.search(rest):
            findings.append(f"FAIL trusted-run-missing {where}: the line for {name!r} names no "
                            f"`run <id>` - write the run that showed this worker reporting this "
                            f"obstacle; a trust with no run behind it is a hunch")


def check_sections(lines: list[str], rel: str, findings: list[str]) -> None:
    """The four level-two sections, in the order the file is read in, each with
    at least one line under it."""
    headings = heading_lines(lines)
    bodies: dict[str, int] = {}
    last = -1
    for n, head in headings:
        if not head.startswith("## "):
            continue
        if head not in SECTIONS:
            findings.append(f"FAIL section-name {rel}:{n}: `{head}` is not one of the four "
                            f"section names the pattern fixes - move its lines into the section "
                            f"they belong to: Route facts, Ready for, Trusted to report, Pairs")
            continue
        if head in bodies:
            findings.append(f"FAIL section-name {rel}:{n}: `{head}` is written twice - one section "
                            f"is one heading; merge the second copy into the first")
            continue
        index = SECTIONS.index(head)
        if index < last:
            findings.append(f"FAIL section-name {rel}:{n}: `{head}` is written after "
                            f"`{SECTIONS[last]}` - the four sections are read in one order: "
                            f"{', '.join(SECTIONS)}")
            continue
        bodies[head] = n
        last = index

    where = f"{rel}:1" if not headings else f"{rel}:{headings[0][0]}"
    for head in SECTIONS:
        if head not in bodies:
            findings.append(f"FAIL section-name {where}: no `{head}` section - the four section "
                            f"names are fixed, so write the heading and fill it")
            continue
        start = bodies[head] - 1
        end = section_end(start, headings, len(lines))
        if not any(raw.strip() for raw in lines[start + 1:end]):
            findings.append(f"FAIL section-silent {rel}:{bodies[head]}: `{head}` has no line "
                            f"under it - write `- none recorded.` or `- none yet.` on a line of "
                            f"its own when the runs have shown nothing")

    open_types: set[str] = set()
    if "## Pairs" in bodies:
        start = bodies["## Pairs"] - 1
        open_types = check_pairs(lines, start, section_end(start, headings, len(lines)), rel, findings)

    if "## Ready for" in bodies:
        start = bodies["## Ready for"] - 1
        check_ready(lines, start, section_end(start, headings, len(lines)), bodies["## Ready for"],
                    rel, open_types, findings)

    if "## Trusted to report" in bodies:
        start = bodies["## Trusted to report"] - 1
        check_trusted(lines, start, section_end(start, headings, len(lines)), rel, findings)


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
    check_opening(lines, findings, rel, tables, models)
    check_sections(lines, rel, findings)


def models_beside(path: Path) -> Path:
    """The `models.toml` a worker file's endpoint names are checked against: the
    file beside the worker folder's own folder, which is the machine folder,
    falling back to the folder the file itself sits in. A worker file copied out
    of the machine folder is checked for its shape; its endpoint name is checked
    where a `models.toml` is found."""
    for folder in (path.parent.parent, path.parent):
        if (folder / MODELS_FILE).is_file():
            return folder / MODELS_FILE
    return path.parent / MODELS_FILE


def read_tables(models: Path) -> dict[str, dict[str, str]] | None:
    """The endpoint tables of one folder, or None when the folder holds no
    readable `models.toml`: the names on the `Endpoint:` lines are then not
    checked here, and the models-format gate is the one that says why."""
    if not models.is_file():
        NOTES.append(f"WARN endpoint-tables-missing {models.as_posix()}: this folder holds "
                     f"no {MODELS_FILE}, so the names on the `Endpoint:` lines are not checked "
                     f"here - the models-format gate owns that file")
        return None
    try:
        return tables_of(models.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as error:
        NOTES.append(f"WARN endpoint-tables-unreadable {models.as_posix()}: the machine's "
                     f"endpoint tables cannot be read ({error}), so no `Endpoint:` name is "
                     f"checked here - the models-format gate reads this file and reports what "
                     f"is wrong with it")
        return None


def machine_targets(root: Path) -> list[Path]:
    """The worker files of one machine: every `WORKER.md` in a folder directly
    under its `workers` folder. A file sitting in `workers` itself names no
    worker, and a folder under `workers` that holds no `WORKER.md` is a worker
    no run has filed anything about."""
    workers = root / WORKERS_FOLDER
    if not workers.is_dir():
        return []
    return sorted(path for path in workers.glob("*/WORKER.md") if path.is_file())


def print_enums() -> int:
    """The three closed lists, one line each, as the file that owns them states
    them: the point of printing them is that nothing else carries them. The
    fourth line names the counters a `prevented` pair may not name, the ones the
    main agent applies on each dispatch; there are none yet."""
    for name, values in ENUMS:
        print(f"{name}: {', '.join(values)}")
    print(f"Per dispatch: {', '.join(PER_DISPATCH_COUNTERS) or 'none yet'}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1].lower() == "--enums":
        return print_enums()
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
    workers_present = True
    if root.is_file():
        targets = [root]
        models = models_beside(root)
    else:
        targets = machine_targets(root)
        models = root / MODELS_FILE
        workers_present = (root / WORKERS_FOLDER).is_dir()
    tables = read_tables(models)

    if not workers_present:
        findings.append(f"FAIL workers-missing {root.as_posix()}: no `{WORKERS_FOLDER}` folder here "
                        f"- the argument of this gate is a machine folder, the folder that holds "
                        f"`{WORKERS_FOLDER}` and `{MODELS_FILE}`, which on this machine is "
                        f"{DEFAULT_MACHINE_FOLDER}; create the `{WORKERS_FOLDER}` folder and the "
                        f"worker folder under it, as the author-delegate procedure writes them")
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
