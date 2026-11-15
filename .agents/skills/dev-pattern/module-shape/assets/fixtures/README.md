# Fixture trees for the module tree gate

Fake repositories, each with a `modules/` tree, used to prove the gate fires. Point the gate at one as if it were a repo root:

```
python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py \
  .agents/skills/dev-pattern/module-shape/assets/fixtures/illegal
```

`legal/` must come back clean with no warning printed. It holds one module of every kind in its place - an operation `m_agent` with a child operation, an extension and its own `internal/`; two bindings; two libraries, one importing the other; a contract; an entry that imports dynamically - and each import its kind may make. Its binding `b_assistant` triggers both warnings and keeps them under `## Kept warnings` in its charter.

`illegal/` must produce one FAIL per planted violation:

- kind and place: `modules/_stuff/`, a fourth underscore folder; `modules/l_misplaced/`, a library outside `_libraries/`; `m_agent/b_inner/`, a binding inside an operation; `modules/shared.py`, a loose file; a charter inside `internal/`;
- operations: a child importing its sibling (`m_actions/run.py`), a child importing its parent (`m_memory/store.py`), an operation importing its extension (`m_agent/agent.py`), an operation importing a binding (`m_other/thing.py`), a sibling reached through `from modules import m_agent`, code importing `modules/shared.py`, a child importing its parent's `internal/`, and `importlib` outside an entry;
- other kinds: an extension importing an operation that is not its parent, a library importing an operation, a binding importing an entry, a cycle between two libraries, a cycle between two bindings, and a contract importing a package and defining a function.

The two bindings in the cycle also print a `should-flatten` warning each, which never fails. The gate skips any path containing `assets/fixtures`, so these files never count as real code when it walks the actual repo - without that exclusion, a fixture that deliberately breaks the import laws would break the build it exists to test.
