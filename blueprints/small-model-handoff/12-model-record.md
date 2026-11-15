# Small-model handoff — model record

Status: draft

Assumes: [11-global-context.md](11-global-context.md) for the caps, [01-ARCHITECTURE.md](01-ARCHITECTURE.md) for where the record lives, and [00-VISION.md](00-VISION.md) for the names.

## 🎯 What this topic has to achieve

Testing prompts measure a smaller model before a class of work is handed to it. The result is stored so the next session does not repeat the prompts.

- A model with no record is not handed real work. The planner writes those assignments.
- A class is handed off only after five runs of that class in which the worker received a handoff, the patch the planner kept (rather than rewrote) passed the project check, that handoff was at most half the patch, and the planner's token count was lower than when the planner wrote the class itself. Five is a trial minimum.
- A quirk line enters the record only when it changes a failed testing prompt and a prompt that already passed still passes.
- Both token bills and the wall time are stored. The automatic rule uses the planner's tokens and the project check. The worker's token bill is stored beside them and does not yet flip the decision; the cap on that bill is open, under Risks.

## 🧩 How it works

One record per model id, written as a block in this file while the question is open. A conclusion that should bind every later session moves into `implement-handoff` or `handoff-format`, and this file's copy of that conclusion is removed in the same change. Run blocks stay in this file until that happens. [01-ARCHITECTURE.md](01-ARCHITECTURE.md) is where that placement is decided.

```text
model_id: example-small
format_version: 1
prompt_version: 1
excerpt: off
max_do_not: 4
max_pointers: 6
min_runs: 5
delegate:
  tiny: no
  single-file: no
failed_constraints:
  - no-new-file
quirk:
  - report the stated check's failure and stop
```

- **`format_version`** matches the handoff format. **`prompt_version`** changes when the quirk lines change. Either change makes the delegate lines untrusted, and the testing prompts run again before those lines may say yes.
- **Classes** start as `tiny` and `single-file`. `tiny` is an assignment half the patch is expected to reject. `single-file` is an assignment whose patch can be longer than the handoff. A class not listed here is not delegated.
- **`max_do_not`, `max_pointers`, and `excerpt`** in the illustration are placeholders. Testing prompts replace them. They are not measured caps.

Each run appends one block in this file. The numbers below illustrate the fields. They are not a measured run.

```text
model_id: example-small
assignment_class: single-file
arm: format
handoff_chars: 420
patch_chars: 1600
estimate_chars: 1500
planner_tokens: 900
worker_tokens: 2200
wall_seconds: 40
stated_check: pass
project_check: pass
planner_rewrote: no
```

- **`arm`** is `planner` when the planner wrote the code, `format` when the worker received a handoff, or `pasted` when the prompt pasted related source instead.
- **A delegate line may become `yes`** only when at least `min_runs` rows of that class have `arm: format`, the patch the planner kept passed the project check, `handoff_chars` is at most half of `patch_chars`, and the median planner tokens on those rows are below the median on the `planner` rows of the same class.
- **A rewrite is not a cheap success.** A row where the planner rewrote the patch counts toward the planner's cost.
- **Testing prompts** run when `model_id`, `format_version`, or `prompt_version` changes, and when a class has fewer than `min_runs` format rows. They do not run before every real task.

Admitting a quirk line:

1. Run the testing prompt with the Quirk section omitted.
2. Write one candidate line that names the habit the run showed.
3. Run that prompt again, and run one prompt that already passed.
4. Keep the line only if the failed prompt's scored habit changed and the passed prompt still passes.
5. Bump `prompt_version`. Delegate lines go back to `no` until the minimum runs exist again at that version.

## ⚖️ Decisions

- **Five format rows is the trial minimum before a class may be delegated.** One pass can be luck, and the first manual trial is one row, not an authorization. The other conditions are the list above: project check, half the patch, and planner tokens. This rules out delegating on the first success. Replacing five is an edit to this decision after the test plan has more than one run to count.
- **The automatic rule watches planner tokens and the project check.** Wall time and worker tokens are stored so a fast, expensive worker is visible. This rules out authorizing a handoff because the worker returned quickly. A numeric cap on worker tokens is not set here; it is the open risk below.
- **A quirk line is admitted only by the five steps above.** A line that does not move a result is dropped, which is what keeps the Quirk section short. This rules out a standing paragraph of advice copied into every handoff.

## ⚠️ Risks and edge cases

- **No cap on the worker's token bill yet.** The record stores the bill. Which multiple of the planner-alone cost counts as a loss is unanswered until the first measured runs exist. Until it is answered, a person reading the run block can reject a row the automatic rule accepted.
- A record from a different `format_version` or `prompt_version` looks complete and is treated as untrusted. The failure mode, if that check is skipped, is a delegate line measured on a handoff the worker no longer receives.
- `tiny` staying at `no` is a success of half the patch, not a missing measurement.
