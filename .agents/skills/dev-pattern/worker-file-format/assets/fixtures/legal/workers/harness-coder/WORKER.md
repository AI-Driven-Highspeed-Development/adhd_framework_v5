# Worker: the harness's own code_reviewer agent
Endpoint: llama-3-1-8b
Called: the harness's own `code_reviewer` subagent, dispatched by name
Stamp: model = Llama-3.1-8B-Instruct; tools = as the harness defines, unchecked; boundary = as the harness defines, unchecked; gets = as the harness defines, unchecked
Stamp: model = Llama-3.1-8B-Instruct; tools = as the harness defines, unchecked; boundary = as the harness defines, unchecked; gets = the harness's own review prompt, plus the repository's AGENTS.md
Probed: 2026-11-30, by run 20261130-1610

## Standing instructions
The standing instructions of `code_reviewer` are the harness's; none is sent with the task.

## What it can do
### It names the file a change breaks before it names a fix
Evidence: 3 of 4 runs; conditions: a diff of under 200 lines; runs: 20261124-1410, 20261127-1120, 20261130-1610
Lead action: read its first paragraph before reading the diff.
Last confirmed: 2026-11-30, by run 20261130-1610

## What it must be told
Unknown. No run has shown it yet.

## What must not be trusted alone
### It calls a passing test suite proof of the change
Evidence: 2 of 4 runs; conditions: a task with no test written for the change; runs: 20261124-1410, 20261130-1610
Lead action: read the diff for the test that exercises the change, and run it.
Last confirmed: 2026-11-30, by run 20261130-1610
