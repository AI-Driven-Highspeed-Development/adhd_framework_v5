# Worker: Qwen3-Coder on the local server
Endpoint: qwen-3-coder
Called: run `python modules/_entries/e_agent_worker.py dispatch --worker qwen` with the task file path
Stamp: model = Qwen3-Coder-480B; tools = agent-worker tools v3; boundary = allow list in the tool adapter, plus one worktree per run; gets = the system text in the adapter, plus the module charter it is handed before the task
Probed: 2026-11-30, by run 20261130-1015

## Standing instructions
One file per task, stated by path. Report the paths touched at the end, one per line.

## What it can do
### It carries a task that touches one file to the end
Evidence: 4 of 5 runs; conditions: a task naming one file and its test; runs: 20261120-0905, 20261124-1410, 20261127-1120, 20261130-1015
Lead action: dispatch the one-file task and skip the plan review.
Last confirmed: 2026-11-30, by run 20261130-1015

## What it must be told
### It needs the test command written in the task
Evidence: 5 of 5 runs; conditions: any task handed to this endpoint; runs: 20261120-0905, 20261124-1410, 20261127-1120, 20261130-1015, 20261130-1610
Lead action: write the exact test command in the task file, in the standing instructions' words.
Last confirmed: 2026-11-30, by run 20261130-1610

## What must not be trusted alone
### It writes a second helper when it is told to reuse one
Evidence: 3 of 5 runs; conditions: a task naming an existing helper; runs: 20261120-0905, 20261124-1410, 20261127-1120
Lead action: read the diff for a new helper before trusting the change.
Last confirmed: 2026-11-27, by run 20261127-1120
