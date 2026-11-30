#!/usr/bin/env python3
"""check_models.py - the gate of the models-format pattern skill.

The model endpoints a main agent can call live in one folder on each machine -
the **machine folder**, by default ~/.config/adhd, a git clone every project on
that machine reads - so that one list serves every project. The argument is that
one path. The gate reads two files in it and walks no tree:

  models.toml         one table per endpoint, shared through git. A table's name
                      is the endpoint name a worker file points at: lowercase
                      letters, digits and hyphens. Each table carries exactly
                      four keys - model_name, context_tokens, thinking, cost.
  models.local.toml   what this machine serves each endpoint at, and whether it
                      can reach it. One table per endpoint of models.toml, named
                      the same, holding one or more of served_at, model_name,
                      reachable. The file is this machine's own and is never
                      committed.

The gate checks the shape a script can see: that each file loads as TOML, that
every table is named as an endpoint is named, that each table carries the keys
the pattern fixes and no others, and that every value has the type that key
takes. What a file says - whether a cost is true, whether a context is big
enough, whether an address answers - is review's job; the gate opens no
connection.

FAIL labels:
  models-missing   the machine folder holds no models.toml. Copy the pattern's
                   assets/models.toml.tmpl to <machine folder>/models.toml and
                   write one table per endpoint; the endpoints a main agent can
                   call are written there and nowhere else.
  models-parse     models.toml, or models.local.toml, does not load as TOML -
                   the reason carries the parser's line. Open the file named and
                   fix the line it points at.
  endpoint-name    a table of models.toml is named with something other than
                   lowercase letters, digits and hyphens. Rename it to that
                   shape, and rename the `Endpoint:` line of every worker that
                   names it: the name is the key every other file joins on, and
                   a capital, a space or an underscore makes two names of one.
  key-missing      a table of models.toml leaves out one of the four keys -
                   model_name, context_tokens, thinking, cost. Write it; a key
                   left out is a question every reader answers for itself.
  key-unknown      a key outside the lists the pattern fixes - the four of
                   models.toml, the three of models.local.toml. Drop the line,
                   or move what it says to the file that owns it: an endpoint
                   fact in the local file, a machine fact in the shared one.
  value-type       a value of the wrong type, or an empty string. context_tokens
                   is an integer; thinking and reachable are true or false; every
                   other key is a non-empty string. Write the value in the type
                   the key takes - a number written as text is text every reader
                   must parse before use, and an empty string states nothing.
  local-orphan     a table of models.local.toml names no endpoint of models.toml.
                   Rename it to the endpoint this machine serves, or drop it; a
                   machine's note about an endpoint no project can call is a note
                   nobody reads, and it hides the endpoint it meant.
  local-empty      a table of models.local.toml with no key in it. Write what this
                   machine serves that endpoint at, or drop the table; a table
                   with no key says the machine has an opinion and states none.

WARN labels:
  machine-folder-missing  the path is no folder on this machine, so the endpoints
                          of this machine are written nowhere it can read. A
                          project must still commit: a machine with no machine
                          folder has no endpoints to call, and the absence is
                          this machine's fact, not the project's.

Stdlib only; exit 0 = clean, 1 = violations, 2 = usage.

Usage: python3 check_models.py <machine-folder>
"""
from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

MODELS_NAME = "models.toml"
LOCAL_NAME = "models.local.toml"

# An endpoint name is what a worker's `Endpoint:` line repeats, so it takes the
# shape every other name in the framework takes: lowercase letters, digits, and
# single hyphens between them.
ENDPOINT_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

MODEL_KEYS = ("model_name", "context_tokens", "thinking", "cost")
MODEL_KEY_WHY = {
    "model_name": "write the name the endpoint itself gives the model, in quotes",
    "context_tokens": "write the window in tokens, as a number",
    "thinking": "write true when it can be told to reason, false when it cannot",
    "cost": "write, in plain words, what one call costs the owner",
}
LOCAL_KEYS = ("served_at", "model_name", "reachable")
LOCAL_KEY_WHY = {
    "served_at": "write the address this machine serves the endpoint at, in quotes",
    "model_name": "write the name this machine's server answers to, in quotes",
    "reachable": "write true when this machine can reach it, false when it cannot",
}

HEADER_RE = re.compile(r'^\[\s*(?:"([^"]+)"|([^"\[\].]+))\s*\]\s*$')
KEY_RE = re.compile(r'^\s*(?:"([^"]+)"|([A-Za-z0-9_-]+))\s*=')


def describe(value: object) -> str:
    """A value as a reader of a FAIL line names it: the words on the page, not
    the Python type behind it."""
    if isinstance(value, bool):
        return "the word " + ("true" if value else "false")
    if isinstance(value, str):
        return f"the text {value!r}"
    if isinstance(value, (int, float)):
        return f"the number {value}"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "a table"
    return f"a {type(value).__name__}"


def line_index(text: str) -> tuple[dict[str, int], dict[tuple[str, str], int]]:
    """(table -> line, (table, key) -> line) for one TOML file read as text.
    The gate needs a place to point a FAIL line at, not a second parser: a name
    the parser accepted is a name this scan finds on its own line, and a name
    this scan misses is a name that made the file fail to load anyway."""
    tables: dict[str, int] = {}
    keys: dict[tuple[str, str], int] = {}
    table = ""
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        m = HEADER_RE.match(line)
        if m:
            table = (m.group(1) or m.group(2) or "").strip()
            if table:
                tables.setdefault(table, n)
            continue
        m = KEY_RE.match(line)
        if m and table:
            key = (m.group(1) or m.group(2) or "").strip()
            if key:
                keys.setdefault((table, key), n)
    return tables, keys


def value_problem(key: str, value: object) -> str:
    """What is wrong with the value written for `key`, in the words of the fix,
    or an empty string when it has the type the key takes. A bool is a subclass
    of int in Python, so a number is tested for being a bool first: `thinking = 1`
    is an integer, not the yes-or-no the key asks for."""
    if key == "context_tokens":
        if isinstance(value, bool) or not isinstance(value, int):
            return f"is {describe(value)}, not an integer"
    elif key in ("thinking", "reachable"):
        if not isinstance(value, bool):
            return f"is {describe(value)}, not true or false"
    elif isinstance(value, str):
        if not value.strip():
            return "is empty"
    else:
        return f"is {describe(value)}, not a string"
    return ""


def load(path: Path, findings: list[str]) -> tuple[dict | None, str]:
    """(the file's TOML, its text), with None for a file that has no TOML and the
    reason already in `findings`. Its text comes back even when the file does not
    load, so a name written in it can still be pointed at. An empty file is legal
    TOML and names no endpoint: the list of endpoints is what the file writes, not
    its size."""
    rel = path.as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        findings.append(f"FAIL models-parse {rel}: the file is not UTF-8 text - save it as "
                        f"UTF-8, the one encoding every tool here reads")
        return None, ""
    except OSError as error:
        findings.append(f"FAIL models-parse {rel}: the file cannot be read ({error}) - make it "
                        f"readable, or remove it from the machine folder")
        return None, ""
    try:
        return tomllib.loads(text), text
    except tomllib.TOMLDecodeError as error:
        line = getattr(error, "lineno", 0) or 1
        findings.append(f"FAIL models-parse {rel}:{line}: the file does not load as TOML ({error}) "
                        f"- open it at line {line} and fix that line; every table is written "
                        f"`[endpoint-name]` on its own line, and every value is text in quotes, a "
                        f"number, or true/false")
        return None, text


def check_models_toml(path: Path, text: str, data: dict) -> tuple[list[str], list[str]]:
    """The endpoints of the machine: (their names, the findings against them)."""
    rel = path.as_posix()
    tables, keys = line_index(text)
    endpoints: list[str] = []
    findings: list[str] = []
    for name, table in data.items():
        where = f"{rel}:{tables.get(name, 1)}"
        if not isinstance(table, dict):
            findings.append(f"FAIL value-type {where}: {name} is written as {describe(table)}, not "
                            f"a `[{name}]` table - an endpoint is a table, so write its four keys "
                            f"under `[{name}]`")
            continue
        endpoints.append(name)
        if not ENDPOINT_NAME.fullmatch(name):
            findings.append(f"FAIL endpoint-name {where}: the endpoint is named {name!r} - a name is "
                            f"lowercase letters, digits and hyphens, as in `qwen-coder`; rename the "
                            f"table, and rename the `Endpoint:` line of every worker that names it")
        for key in MODEL_KEYS:
            if key not in table:
                findings.append(f"FAIL key-missing {where}: the endpoint {name!r} writes no "
                                f"{key} - {MODEL_KEY_WHY[key]}")
        for key in table:
            line = keys.get((name, key), tables.get(name, 1))
            if key not in MODEL_KEYS:
                findings.append(f"FAIL key-unknown {rel}:{line}: {name}.{key} is not a key an "
                                f"endpoint carries - the four are {', '.join(MODEL_KEYS)}; drop "
                                f"the line, or write it in {LOCAL_NAME} when it is this machine's "
                                f"own fact")
                continue
            problem = value_problem(key, table[key])
            if problem:
                findings.append(f"FAIL value-type {rel}:{line}: {name}.{key} {problem} - "
                                f"{MODEL_KEY_WHY[key]}")
    return endpoints, findings


def check_local_toml(path: Path, text: str, data: dict, endpoints: list[str]) -> list[str]:
    """What this machine serves, against the endpoints the shared file names."""
    rel = path.as_posix()
    tables, keys = line_index(text)
    findings: list[str] = []
    for name, table in data.items():
        where = f"{rel}:{tables.get(name, 1)}"
        if not isinstance(table, dict):
            findings.append(f"FAIL value-type {where}: {name} is written as {describe(table)}, not "
                            f"a `[{name}]` table - the file is one table per endpoint, each "
                            f"carrying the keys this machine answers for")
            continue
        if name not in endpoints:
            listed = ", ".join(endpoints)
            findings.append(f"FAIL local-orphan {where}: [{name}] names no endpoint of "
                            f"{MODELS_NAME}, which writes {listed} - rename the table to the "
                            f"endpoint this machine serves, or drop it")
            continue
        if not table:
            findings.append(f"FAIL local-empty {where}: [{name}] carries no key - write "
                            f"{', '.join(LOCAL_KEYS)}, any of them, the ones this machine knows, "
                            f"or drop the table")
            continue
        for key in table:
            line = keys.get((name, key), tables.get(name, 1))
            if key not in LOCAL_KEYS:
                findings.append(f"FAIL key-unknown {rel}:{line}: {name}.{key} is not a key of this "
                                f"machine's own file - the three are {', '.join(LOCAL_KEYS)}; drop "
                                f"the line, or write it in {MODELS_NAME} when every machine shares it")
                continue
            problem = value_problem(key, table[key])
            if problem:
                findings.append(f"FAIL value-type {rel}:{line}: {name}.{key} {problem} - "
                                f"{LOCAL_KEY_WHY[key]}")
    return findings


def check_endpoint_names(path: Path, text: str, findings: list[str]) -> None:
    """Every `[name]` header of one file whose name is not a name an endpoint can
    carry. Used on a file that loaded as no endpoints at all: the parser stops at
    the first fault, so an endpoint named `Qwen Local` would go unreported, and it
    is the fault a reader can act on - a name is a name with or without the file
    loading, and both faults get their own line."""
    rel = path.as_posix()
    tables, _ = line_index(text)
    for name, n in sorted(tables.items(), key=lambda item: item[1]):
        if not ENDPOINT_NAME.fullmatch(name):
            findings.append(f"FAIL endpoint-name {rel}:{n}: the endpoint is named {name!r} - a name is "
                            f"lowercase letters, digits and hyphens, as in `qwen-coder`; rename the "
                            f"table, and rename the `Endpoint:` line of every worker that names it")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    folder = Path(argv[1])
    if not folder.is_dir():
        print(f"WARN machine-folder-missing {folder}: there is no machine folder {folder} on this "
              f"machine, so the endpoints it can call are written nowhere the gate can read - "
              f"a machine with no machine folder has no endpoints to call, and its projects "
              f"commit anyway")
        print(f"check_models: no machine folder at {folder}, 0 violation(s)")
        return 0
    findings: list[str] = []
    checked = 0
    models = folder / MODELS_NAME
    local = folder / LOCAL_NAME
    endpoints: list[str] = []
    models_read = False
    if models.is_file():
        data, text = load(models, findings)
        checked += 1
        models_read = data is not None
        if data is not None:
            endpoints, found = check_models_toml(models, text, data)
            findings += found
        if not endpoints and text.strip():
            # Nothing loaded as an endpoint: the file is empty of tables, or it did
            # not parse. A name written in brackets is still a name, and often the
            # only fault a reader can act on, so it is judged by shape as well.
            check_endpoint_names(models, text, findings)
    else:
        findings.append(f"FAIL models-missing {models.as_posix()}: the machine folder has no "
                        f"{MODELS_NAME} - copy the pattern's assets/models.toml.tmpl to that name "
                        f"and write one table per endpoint; the endpoints a main agent can call "
                        f"are written here and nowhere else, and with no file the gate reads no "
                        f"{LOCAL_NAME} either")
    if local.is_file():
        checked += 1
        local_data, local_text = load(local, findings)
        # The machine's file is judged against the endpoints the shared file names,
        # and there is no such list when models.toml did not load: a table written
        # there cannot be called an orphan of a file nobody read.
        if models_read and local_data is not None:
            findings += check_local_toml(local, local_text, local_data, endpoints)
    for line in findings:
        print(line)
    print(f"check_models: checked {checked} file(s) of {folder}, {len(findings)} violation(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
