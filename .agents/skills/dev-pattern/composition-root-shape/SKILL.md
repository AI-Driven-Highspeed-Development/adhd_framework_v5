---
name: composition-root-shape
description: >
  What does a correct entry look like - the one file that reads settings and
  secrets, builds modules with them and starts a process? Use when wiring a
  module into a product, writing or reviewing a file in modules/_entries/,
  adding a value that differs between installations
  (an address, a port, a model name, an API key), editing a file under
  project/config/ or the root .env.example, or when os.environ, os.getenv or
  load_dotenv appears anywhere under modules/.
metadata:
  category: dev-pattern
  version: "4"
  requires: ""
  gates: "check_env_reads, check_config"
  applies-to: "modules/**, project/config/**, .env.example"
---

# Composition root shape

## When
Any work on the code that starts a running product: writing a new entry, wiring a module into an existing one, giving a module its state directory, a setting or a secret, or reviewing a diff that reads the environment. Entries, which together are the composition root, are defined in the [root charter](../../../../AGENTS.md), Part I, section The module system, and what they hand over in section Storage and config; this pattern shows what following both looks like. The modules an entry builds have their own shape, in [module-shape](../module-shape/).

## The way
An entry is one file directly in `modules/_entries/`, named `e_<name>.py`; its location is what makes it an entry, and no marker line repeats that. It is the only code that may read the environment or an instance config file. Nothing imports it, and a project has one per process it starts. When several modules must be joined - accounts handed to a page, a product's tools handed to an agent - the joining is a binding's job, and the entry builds the binding; an entry holds no logic beyond reading, converting, building and starting. A new one starts from [assets/entry.py.tmpl](assets/entry.py.tmpl).

Its work runs in one order: load secrets, read settings, then build the module and hand everything over. Excerpt from the template:

```python
# ...
STATE = REPO / "project" / "state" / "__MODULE_PATH__"
CONFIG = REPO / "project" / "config" / "__MODULE_PATH__.toml"

# Env name -> toml key. A variable present in the environment wins.
_OVERRIDES = {
    "__ENV_NAME__": "__TOML_KEY__",
}

def _settings() -> dict:
    if not CONFIG.is_file():
        raise SystemExit(f"missing instance config: {CONFIG}")
    cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    for env_name, key in _OVERRIDES.items():
        if env_name in os.environ:
            cfg[key] = os.environ[env_name]
    cfg["__INT_KEY__"] = int(cfg["__INT_KEY__"])
    return cfg

def _secret(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise SystemExit(f"{name} is not set. Copy .env.example to .env and fill it in.")
    return value

def main(argv: list[str]) -> None:
    _load_env()
    cfg = _settings()
    from modules.__BINDING_OR_MODULE__ import build  # reads no environment and no config itself
    build(state_dir=STATE, api_key=_secret("__SECRET_ENV_NAME__"), **cfg).run()
```

The required parts:

- **It sits directly in `modules/_entries/`.** The module tree gate fails anything that imports a file there, and the environment gate fails a read of the environment anywhere else; a file elsewhere carrying the old `# adhd:composition-root` line gets no exemption.
- **The state directory is the module's whole path mirrored under `project/state/`,** built here and handed in; the module never builds it.
- **Non-secret values live in the instance config of whoever uses them**, `project/config/<module_path>.toml` for a module, or `project/config/_entries/e_<name>.toml` for a setting only the entry itself uses, and a missing file stops the program with its path. A library's code is configured through the settings of the module or entry calling it; the library has no config file.
- **Secrets come from the environment** (loaded from `.env`, which the framework block of [gitignore-format](../gitignore-format/) keeps out of git), read when the entry builds the object that needs them, and a missing secret stops the program with a message saying where to set it.
- **An environment variable overrides a config value only through one table**, so every overridable name is listed in one place.
- **Types are converted here, once.** The module receives an `int`, not a string it has to parse.
- **Every module receives what it needs as named arguments** - its ports, its state directory, each setting - to a constructor, a `build()` call or a module's own `main()`. It holds no default of its own for a value the config supplies; a default belongs in the config file, where it is reviewed with the others.

The instance config is committed and read by people deciding what to change, so it explains itself: a header comment, keys at the top level, and a comment above each key or group of keys. Key names never name a secret.

```toml
# Instance config for m_agent. No secrets.
# The entry that runs m_agent reads this file and passes the values in.

# OpenAI-compatible model server, and the model name sent to it.
model_base_url = "http://127.0.0.1:8765/v1"
model_name = "qwen3.8-27b"
# Port the agent's web page listens on.
port = 8770
```

`.env.example` at the repository root is the committed shape of `.env`. Every name an entry reads appears in it: a secret with an empty or placeholder value, an optional override commented out, each group under a comment saying where its value comes from.

```sh
# API key for the model server: any non-empty value works for a local one;
# a hosted one gives you a key in its account settings.
OPENAI_API_KEY=

# ---- Optional overrides of project/config/m_agent.toml ----
# MODEL_NAME=gpt-4o-mini
```

## Smells
Caught by a gate:

- `os.environ`, `os.getenv` or `load_dotenv` in any file under `modules/` other than an entry, directly or through a name bound to `os` - `check_env_reads` fails these.
- Anything importing an entry - module-shape's gate, `verify_modules`, fails this as `import-entry`.
- Instance config at a path naming no module, not valid TOML, without a header comment, with a table, with a key group nobody commented, or with a key named like a secret - `check_config` fails these as `config-name`, `config-parse`, `config-header`, `config-flat`, `config-comment` and `config-secret`.
- A name an entry reads that `.env.example` leaves out, a secret with a value that could be real, a group of names with no comment, or a line that is not `NAME=value` - `check_config` fails these as `env-missing`, `env-secret`, `env-comment` and `env-line`.

Review's job:

- `os.getenv("X", "fallback")`, even in an entry: the fallback is a second, unreviewed config.
- An environment override applied anywhere except the override table.
- An entry changing a value without saying so; a correction, such as rewriting a listen address to one a client can reach, prints what it changed.
- Module code opening anything under `project/config/`, or building its own path under `project/state/`.
- A module with a default for a value the config also supplies.
- Logic in an entry beyond reading, converting, building and starting - joining modules belongs in a binding, and a decision the product makes belongs in a module.
- A secret inside a config value, such as a webhook address carrying a random id that grants access: the key name looks harmless, so only a reader can tell.

## Related
- [module-shape](../module-shape/) - the modules an entry builds, and their public surface and ports.

## Coverage
`check_env_reads` parses every `.py` file under `modules/` and fails any read of the environment - `os.environ`, `os.getenv`, those names imported from `os`, or any import from `dotenv` - in a file that is not directly in `modules/_entries/`. It follows `import os as x` and `x = os`, so an alias reads the environment as visibly as `os` itself. It skips `assets/fixtures` when walking the real repo. It does not see a config file opened by path, a state path built in module code, an override applied outside the table, or a silent value rewrite; those Smells stay review's job. The location of entries and the `import-entry` rule are checked by `verify_modules`, whose coverage module-shape states.

`check_config` reads every file under `project/config/` except dotfiles and `README.md`, the root `.env.example`, and every entry in `modules/_entries/` for the environment names it reads. A config file's name must mirror an existing module or entry. A name counts as read when it is a string literal given to `os.environ.get`, `os.getenv`, `os.environ[...]` or `in os.environ`, a key of a dict literal whose keys are all upper-case names, or a string literal given to a function in the same file that reads the environment with its parameter; a name built at run time is not seen. It judges key names, never values, and skips `assets/fixtures` when walking the real repo.

## DONE means
- `python3 .agents/skills/dev-pattern/composition-root-shape/scripts/check_env_reads.py .` exits 0, and
- `python3 .agents/skills/dev-pattern/composition-root-shape/scripts/check_config.py .` exits 0, and
- `python3 .agents/skills/dev-pattern/module-shape/scripts/verify_modules.py .` exits 0, and
- the diff shows none of the review-only Smells above.
