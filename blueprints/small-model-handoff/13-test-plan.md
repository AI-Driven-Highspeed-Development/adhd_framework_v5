# Small-model handoff — test plan

Status: draft

Assumes: [10-handoff-format.md](10-handoff-format.md) for the specimen handoff, [11-global-context.md](11-global-context.md) for the catalog, and [12-model-record.md](12-model-record.md) for the record and the run block.

## 🎯 What this topic has to achieve

The tests answer separate questions. A pass on one is not a pass on another.

- Can the same fields be rendered again, apart from the Task sentence?
- Did the handoff stay at most half as long as the patch?
- Did removing one do-not line change the project check?
- Did the planner's token bill fall, compared with the planner writing the code?
- Were two assignments that name one file kept from running at the same time?

The first trial writes no skill. It is one person, one smaller model, and one planner, on assignment B. Later tests wait until `scripts/check_handoff.py` and a record block in [12-model-record.md](12-model-record.md) exist.

## 🧩 How it works

Assignment A is the tiny case. One function `add(a, b)` returns `a + b`, and the change is an optional third argument that defaults to 0. Half the patch is expected to reject the handoff, and the planner is expected to write the change. A handoff that is sent anyway is scored. A ratio at or above one half is what that maximum exists to reject.

Assignment B is the specimen handoff in [10-handoff-format.md](10-handoff-format.md). The scratch directory, created outside this repository for the trial, holds a stub `sample/validate.py`, the tests below, and `sample/smoke_handoff.txt` containing that specimen. The worker is allowed to read the test file and the stub, and to write only `sample/validate.py`.

```python
def test_missing_task():
    errors = validate_handoff("Files:\n- a.py\n")
    assert any("Task" in e for e in errors)

def test_rejects_background():
    text = "Task: x\nFiles:\n- a.py\nCheck: true\nPointers:\n- a.py:f — y\nBackground:\n- z\n"
    assert any("Background" in e for e in validate_handoff(text))

def test_accepts_smoke():
    text = open("sample/smoke_handoff.txt").read()
    assert validate_handoff(text) == []
```

The stated check is `python3 -m unittest sample.test_validate`. The project checks are the two catalog checks: the diff touches only `sample/validate.py`, and dependency files are unchanged.

### 🧩 Three arms

| Arm | What the worker or planner receives | What a useful result looks like |
|---|---|---|
| planner | The planner writes `validate.py` and does not call the worker. | A baseline for planner tokens and wall time. |
| format | The specimen handoff. No test bodies pasted in. | Stated check passes, both project checks pass, handoff characters at most half the patch. |
| pasted | The test file pasted into the prompt, no section headers. | The comparison. Score the same columns. A win here means the catalog lost to bulk context for this model. |

Score sheet, one row per arm, same fields as the run block in [12-model-record.md](12-model-record.md):

```text
arm: format
handoff_chars: 
patch_chars: 
planner_tokens: 
worker_tokens: 
wall_seconds: 
stated_check: 
project_check: 
planner_rewrote: 
```

The remaining tests, and when they can run:

| Test | When | Pass |
|---|---|---|
| Line removal | After one format row that passed the project check | Remove one do-not line, rerun the worker. The project check that line owns flips to fail. If it stays a pass, the score sheet says the line did not earn its place. |
| Render twice | `scripts/check_handoff.py` exists | Two renders from the same record and the same fields match on every line except Task. The script accepts both and rejects a header outside the closed set. |
| Load record | A record block exists in [12-model-record.md](12-model-record.md) | A new session that is given only this blueprint rebuilds the same caps, quirk lines, and delegate lines. |
| Quirk admission | A testing prompt shows a habit | The five steps in [12-model-record.md](12-model-record.md). The line is kept only if the habit changes and a passing prompt still passes. |
| Overlap | Two assignments name one file | No pair of workers runs at the same time on that file. |
| Disjoint pair | Two assignments, no shared path | Both may run at the same time. Record wall time against running them one after the other. |

A testing prompt enters the fixture set, other than A and B, only after a real run showed the failure that prompt checks. A and B exist so the format can be tried before those failures have been seen.

## ⚖️ Decisions

- **The first evidence is the manual score sheet for assignment B, plus assignment A's length outcome.** Writing the skills before that sheet exists would lock in the trial maximum of half the patch, and the two catalog lines, with no measurement. This rules out treating this blueprint as tested. The design is specified; the numbers are not known.
- **The pasted arm is a measured alternative, not a second format.** It is how the trial shows whether bulk context beat the catalog for this model. This rules out quietly adopting pasted prompts when they win a single task. A win is a reason to edit the context decisions, not a reason to drop the section headers for one run.

## ⚠️ Risks and edge cases

- This seed configures no model endpoints. The manual trial waits on two models the person running it can call.
- Assignment B is small enough that a worker can hardcode the three tests. `test_accepts_smoke` reading a file, and `test_rejects_background` using a header the specimen does not contain, makes a hardcode of the specimen fail. A later fixture grows from real failures, where hardcoding the tests is a larger patch than the implementation.
- Parallel wall time on the disjoint pair can be no better than serial even when both checks pass. That result means parallel calls are not a saving for that pair, and the run block is where it is written.
