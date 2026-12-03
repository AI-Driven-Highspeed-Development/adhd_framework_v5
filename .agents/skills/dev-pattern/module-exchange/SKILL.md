---
name: module-exchange
description: >
  What does a legal module exchange look like - the lockfile that pins an
  imported module, the manifest that publishes one, and the list that curates
  them for others to find? Use when writing or reviewing adhd.lock at the
  repository root, a list.toml in a module folder, publishing a module subtree
  to another repository, or landing one from elsewhere into modules/.
metadata:
  category: dev-pattern
  version: "5"
  requires: ""
  gates: check_exchange
  applies-to: "adhd.lock, modules/**/list.toml"
---

# Module exchange

## When
Any work on the files that carry a module across repository boundaries: writing or reviewing `adhd.lock` at the repository root, a `list.toml` in a module folder, a manifest that travels with a published release, or the landing of a published subtree under `modules/`. A landed module is an ordinary module the moment it arrives - [module-shape](../module-shape/) binds it as always - and this pattern covers only what crosses the edge: the three files, the landing rules, and where a list may live.

## The way

**`adhd.lock` pins every imported module.** One `[[import]]` entry per module, written when the owner approves an import and edited only as a reviewed change. The fingerprint is recorded at the first import; a later landing with a different key fails.

```toml
# adhd.lock - one pinned entry per imported module
[[import]]
from  = "https://github.com/acme/acme-things/releases/tag/m_office-3"
path  = "modules/m_acme/m_office"
stamp = "v35"
hash  = "sha256:..."
key   = "sha256:... - acme's publisher key fingerprint, recorded at first import"
wires = ["modules/_libraries/l_pikmax"]
```

- **`from`, `path`, `stamp` and `hash` are required; `key`, `wires` and `skills` are optional.** A wire records a module outside the landed subtree that its code imports - a library, a contract, or for a landed binding an operation - written down at landing so the tree can be checked without the artifact.
- **`path` names where the subtree landed** - a module path under `modules/`, every component a module name or one of the grouping folders `_libraries` and `_contracts`, present on disk.
- **`stamp` is the framework stamp of the landing**, `hash` the release's content hash, both `key` and `hash` in the form `sha256:` followed by 64 lowercase hex characters.
- **`skills` names the non-`dev-*` skills (patterns and procedures) that travel with the subtree**, each a skill folder path. A skill is bound to a subtree when its `metadata.module` names the subtree (or a path inside it), when a pattern's `applies-to` matches a file inside it, or when it is required by a skill bound that way, so a project that takes a module takes that module's skills and no others.
- **`key` is absent for a landing from a checkout the owner controls**, where the commit named in `from` pins the content. It is present for a release from another publisher, which the landing tool refuses until signature checking is built.

**A landing from a checkout** is made by `land_module.py`, the tool of [create-module](../../dev-procedure/create-module): it copies or updates (`--update`) the subtree and the skills bound to it, removes skills that were unbound on update, writes the entry and syncs one hook line per gate a landed skill owns (preserving the source hook's invocation arguments). Its `unland` subcommand removes a landed module together with its unshared skills, hook lines and lock entry, and is USER-ONLY per the root charter's nuke-and-rebuild rule. Its check, which the commit hook runs, fails when the copy on disk is not the hash in its entry, or when a bound skill is missing or unlisted. An entry is landed the same way, as the one file it is: `modules/_entries/e_<name>.py` has no charter, so there is nothing else to take.

**A published release is a signed subtree closure plus a manifest.** The manifest travels beside the subtree, never sits in this repository, and review checks it against the artifact it accompanies:

| Field | What it states |
|---|---|
| path | the module's path in the publisher's tree, which the closure reproduces |
| version | the publisher's version of this release |
| publisher | who signed it |
| signature | a signature over the subtree and the manifest's other fields |
| stamp | the minimum framework stamp the module's charter speaks against |
| ports | what the module expects to be handed when it is built, and the Protocols it satisfies |
| wires | the modules outside the subtree that its code imports |

Trust lives in the signature, not in the channel: any host can serve the release, because a mirror of a signed artifact adds no risk.

**`list.toml` curates published modules for a use.** It rides a module - a data file on the module's public surface, committed beside its code - or stands in a repository of its own holding editorial work and nothing else; nowhere else, for the repository root and `project/` are closed sets. Its entries carry no `path`: where a module lands is the importer's decision.

```toml
# modules/m_oignon/list.toml - the module's published list
[[module]]
name    = "m_office"
says    = "edits office files; changes are drafts until accepted"
from    = "https://github.com/acme/acme-things/releases"
version = 7
stamp   = "v35"
key     = "sha256:... - acme's publisher key fingerprint"
```

A list is signed by its curator and is never authoritative: an importer chooses its curators the way it chooses its publishers, and a tampered list can achieve at most one first introduction, because the fingerprint recorded in `adhd.lock` catches every swap afterwards.

**The landing rules, in one breath:** the subtree lands as unedited source - a byte-faithful copy is what keeps the pinned hash and the signature verifiable; a name collision lands under a namespace folder (law 6), never by editing the copy; and every import is an owner's decision written into the lockfile - nothing is discovered, nothing lands by itself.

## Smells
Caught by `check_exchange`:

- `adhd.lock` that is not valid TOML (`lock-parse`), holds anything but `[[import]]` entries (`lock-shape`), or an entry with an unknown key (`lock-key`).
- An entry whose `path` is not a module path under `modules/` (`lock-path`), names a directory the tree does not hold (`lock-missing`), whose `stamp` is not a framework stamp (`lock-stamp`), whose `hash` or `key` is not `sha256:` with 64 lowercase hex characters (`lock-hash`), or whose `wires` name a module the tree does not hold (`lock-wire`).
- An entry whose `skills` names something that is not a skill folder path (`lock-skill-shape`), or a skill the tree does not hold (`lock-skill-missing`).
- Caught by `land_module.py . --check`, which reads the same file for the bytes behind each entry: a landed subtree that is not the hash in its entry (`lock-content`), and a skill listed that binds nothing in the subtree, or bound and not listed (`lock-skills`).
- A `list.toml` that is not valid TOML (`list-parse`), holds anything but `[[module]]` entries (`list-shape`), or an entry with an unknown key (`list-key`), carrying a `path` (`list-path`), whose `name` is not a module name (`list-name`), whose `version` is not an integer (`list-version`), whose `stamp` is not a framework stamp (`list-stamp`), or whose `key` is not a fingerprint (`list-fingerprint`).

Review's job:

- A landed subtree that needs a change - the check refuses the copy the moment it differs from its entry; the change goes upstream, or the entry is deleted and the copy declared home-grown.
- A manifest that lies about the artifact beside it - the manifest travels with the release, so no committed check can compare them.
- A signature nobody verified, a curator's honesty, and a closure missing an ancestor - all facts about artifacts this repository never holds.

## Related
- [module-shape](../module-shape/) - the shape a landed module follows the moment it arrives.

## Coverage
`check_exchange` reads `adhd.lock` at the repository root when it exists, and every `list.toml` anywhere under `modules/`. It checks the formats and the facts the tree can prove: paths present, wires held, stamps, hashes and fingerprints well-formed. It skips nothing else, opens no artifacts, verifies no signatures, and never leaves the repository it is given.

## DONE means
- `python3 .agents/skills/dev-pattern/module-exchange/scripts/check_exchange.py .` exits 0, and
- the diff shows none of the review-only Smells.
