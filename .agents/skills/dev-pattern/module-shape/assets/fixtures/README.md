# Fixture trees for the module tree gate

Fake repositories, each with a `modules/` tree, used to prove the gate fires. Point the gate at one as if it were a repo root:

```
python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py \
  .agents/skills/dev-pattern/module-shape/assets/fixtures/illegal
```

`legal/` must come back clean; `illegal/` must produce one FAIL per planted violation: a sibling import, an imported composition root, a sibling reached through `from modules import m_agent`, a loose `modules/shared.py`, a module importing it, and a child importing from its parent's `internal/`. `legal/` includes a module importing its own `internal/`, which stays allowed. The gate skips any path containing `assets/fixtures`, so these files never count as real code when it walks the actual repo - without that exclusion, a fixture that deliberately breaks the import laws would break the build it exists to test.
