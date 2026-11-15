# Small-model handoff — status

Status: active

Assumes: [00-VISION.md](00-VISION.md) for what this blueprint is about and the names it uses

## 📊 Where this work stands

| Step | State | Notes |
|---|---|---|
| Vision, shape, handoff format, context caps, model record, test plan | done | Written in this folder. Trial numbers sit in decision sections of [10-handoff-format.md](10-handoff-format.md) and [12-model-record.md](12-model-record.md). |
| Pattern `handoff-format` and procedure `implement-handoff` | not started | Named in [01-ARCHITECTURE.md](01-ARCHITECTURE.md). Not created. This system is not a module. |
| Manual three-arm trial | not started | [13-test-plan.md](13-test-plan.md). No model endpoint is configured in this seed. |
| Worker-token cap | not started | Open in [12-model-record.md](12-model-record.md). |

## 🔨 Next action

Run assignment B by hand on the three arms in [13-test-plan.md](13-test-plan.md), and run assignment A far enough to record the handoff length against the patch length. Write the score-sheet rows into the Evidence section below.

Done means those rows are filled in, including planner tokens, worker tokens, both checks, and whether the format-arm handoff was at most half the patch. A row that says the format arm lost is a completed trial.

## 📊 Evidence

The design files are written. No arm has been run, so there is no score sheet yet.

`check_blueprint_format: scanned 7 blueprint file(s) across 1 blueprint folder(s) (0 legacy, status line only), 0 violation(s), 0 warning(s)`

## ⚠️ Open

- The cap on the worker's token bill has no number. [12-model-record.md](12-model-record.md) stores the bill and leaves the cap unanswered until the trial rows exist.
- The directory names `handoff-format` and `implement-handoff` are proposals. Say so before either skill is created if a name should be different. [01-ARCHITECTURE.md](01-ARCHITECTURE.md) holds that decision.
