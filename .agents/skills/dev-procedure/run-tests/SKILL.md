---
name: run-tests
description: >
  Use when a change's blueprint or the user request asked for tests, or the
  user asks to run tests directly. Discovers how THIS project runs tests -
  the framework never assumes a language or runner (the hosting project
  may not be Python) - runs them, and reports full honest results that
  feed the post-sanity tests statement. Also owns the gate self-tests, which
  point each gate at the fixtures its pattern skill ships and prove it fails
  for the right reason.
metadata:
  category: dev-procedure
  version: "2"
  requires: ""
  gates: run_gate_tests
---

# Run tests

## When
A blueprint or user request asked for tests for the work at hand, or a direct request to run tests. If neither asked, tests are skipped entirely (the final report's tests statement will read "not done - not requested") and this skill is not invoked.

## Steps
1. **Discover the test mechanism - never assume one.** The ADHD framework's own gates are Python scripts, but the hosting project may be any language. Look in order: (a) what the blueprint or the request specifies; (b) the project's root charter, Part II - projects with tests record their entrypoint there, next to the gates; (c) the project's own conventions (Makefile targets, package scripts, CI config). Nothing found: say so plainly - and if tests were *required* by blueprint or request, that is a blocker to report, not a silent skip.
2. **Run exactly what was scoped.** The blueprint may scope a subset (one module, one area); without scoping, run the full suite as the project defines it. Use the project's real entrypoint command - no improvised runners.
3. **Report honestly.** The report states: what ran (suite or subset), pass/fail counts, duration, and every failure with enough verbatim output to act on. Never hide test failures behind a passing summary.
4. **Handle instability explicitly.** Rerun a failure once to confirm it; a test that passes only on retry is reported as flaky, not as clean. Tests needing services (tunnels, containers, servers) state their dependencies and whether those were actually met.
5. **Feed the result forward.** The outcome becomes the final report's tests statement ("tests: done - what, result"); the post-sanity check consumes it.
6. **After touching any gate script, run the gate self-tests**: `python3 .agents/skills/dev-procedure/run-tests/scripts/run_gate_tests.py .`. Gate self-tests verify that automated checks continue to fail on planted violations, preventing silent test degradation where broken code passes unnoticed.

## Edge cases
- Host project is not Python: expected and correct - the runner is whatever the project declares; pytest is never assumed.
- Test mechanism exists but nothing scopes this change: run the full suite and say so, or ask the user which subset - never guess scope silently.
- Failures unrelated to the change (pre-existing breakage): report them as pre-existing, with evidence (e.g. also fails on the prior commit); never absorb them into this change's verdict without saying so.

## Coverage
`run_gate_tests` points every gate in this repo at fixtures with planted violations and asserts it fails for the right reason, plus a clean fixture asserting it passes. It covers the gates' own behaviour, nothing else - the hosting project's tests are whatever that project declares, and this script knows nothing about them.

## DONE means
- The report states what ran, the counts, and failures verbatim-enough to act on - or the honest "no test mechanism defined" blocker, and
- the result is carried into the final report's explicit tests statement, and
- when a gate script changed: `run_gate_tests.py .` exits 0 with its case-group count in the summary line.
