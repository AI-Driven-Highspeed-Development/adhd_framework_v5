---
name: composition-root-shape
description: >
  What does a correct composition root look like - the file that builds
  modules and hands each its state, settings and secrets? Use when wiring a
  module into a product, writing or reviewing a wire.py or any file marked
  adhd:composition-root, adding a value that differs between installations
  (an address, a port, a model name, an API key), or when os.environ,
  os.getenv or load_dotenv appears anywhere under modules/.
metadata:
  category: dev-pattern
  version: "2"
  requires: ""
  gates: check_env_reads
  applies-to: "modules/**"
---

# Composition root shape

## When
Any work on the code that assembles modules into a running product: writing a new composition root, wiring a module into an existing one, giving a module its state directory, a setting or a secret, or reviewing a diff that reads the environment. The composition root is defined in the [root charter](../../../../AGENTS.md), Part I, section The module system, and what it hands over in section Storage and config; this pattern shows what following both looks like. The modules it assembles have their own shape, in [module-shape](../module-shape/).

## The way
A composition root declares itself on its first line and is the only code that may name concrete modules, read the environment, or read an instance config file. Nothing imports it. It sits with the product it assembles, and a project has one per product. A new one starts from [assets/wire.py.tmpl](assets/wire.py.tmpl).

Its work runs in one order: load secrets, read settings, then build the module and hand everything over. Excerpt from `modules/m_poster_studio/wire.py`:

```python
# adhd:composition-root
# ...
STATE = REPO / "project" / "state" / "m_poster_studio"
CONFIG = REPO / "project" / "config" / "m_poster_studio.toml"

# Env name -> toml key. A variable present in the environment wins.
_OVERRIDES = {
    "PUBLIC_BASE_URL": "public_base_url",
    "OPENAI_BASE_URL": "openai_base_url",
    "MODEL_NAME": "model_name",
    # ...
}

def _settings() -> dict:
    if not CONFIG.is_file():
        raise SystemExit(f"missing instance config: {CONFIG}")
    cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    for env_name, key in _OVERRIDES.items():
        if env_name in os.environ:
            cfg[key] = os.environ[env_name]
    # ...
    cfg["file_port"] = int(cfg["file_port"])
    return cfg

def bind() -> dict:
    """Inject state and settings. Call before importing the package."""
    # ...
    _load_env()
    cfg = _settings()
    # ...
    from poster_studio.config import bind as bind_config
    bind_config(state_dir=STATE, public_base_url=str(cfg["public_base_url"]))
    return cfg
```

The required parts:

- **The marker `# adhd:composition-root` is the first line.** The module tree gate lets only a marked file name concrete modules, and fails anything that imports one.
- **The state directory is the module's path mirrored under `project/state/`,** built here and handed in; the module never builds it.
- **Non-secret values live in the module's instance config**, `project/config/<module_path>.toml`, and a missing file stops the program with its path.
- **Secrets come from the environment** (loaded from `.env`), read when the root builds the object that needs them, and a missing secret stops the program with a message saying where to set it.
- **An environment variable overrides a config value only through one table**, so every overridable name is listed in one place.
- **Types are converted here, once.** The module receives an `int`, not a string it has to parse.
- **Every module receives what it needs as named arguments** - its parent handle and ports, its state directory, each setting - to a constructor, a `bind()` call or an entry point's `main()`. It holds no default of its own for a value the config supplies; a default belongs in the config file, where it is reviewed with the others.

## Smells
Caught by a gate:

- `os.environ`, `os.getenv` or `load_dotenv` in any file under `modules/` other than a composition root - `check_env_reads` fails these.
- Anything importing a composition root - module-shape's gate, `verify_modules`, fails this as `import-root`.

Review's job:

- `os.getenv("X", "fallback")`, even in the root: the fallback is a second, unreviewed config.
- An environment override applied anywhere except the override table.
- The root changing a value without saying so; a correction, such as rewriting a listen address to one a client can reach, prints what it changed.
- Module code opening anything under `project/config/`, or building its own path under `project/state/`.
- A module with a default for a value the config also supplies.
- Logic in the root beyond reading, converting and handing over - a decision the product makes belongs in a module.

## Related
- [module-shape](../module-shape/) - the modules a composition root builds, and their public surface and ports.

## Coverage
`check_env_reads` parses every `.py` file under `modules/` and fails any read of the environment - `os.environ`, `os.getenv`, those names imported from `os`, or any import from `dotenv` - in a file not marked `# adhd:composition-root`. It skips `assets/fixtures` when walking the real repo. It does not see a config file opened by path, a state path built in module code, an override applied outside the table, or a silent value rewrite; those Smells stay review's job. The marker and `import-root` rules are checked by `verify_modules`, whose coverage module-shape states.

## DONE means
- `python3 .agents/skills/dev-pattern/composition-root-shape/scripts/check_env_reads.py .` exits 0, and
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- the diff shows none of the review-only Smells above.
