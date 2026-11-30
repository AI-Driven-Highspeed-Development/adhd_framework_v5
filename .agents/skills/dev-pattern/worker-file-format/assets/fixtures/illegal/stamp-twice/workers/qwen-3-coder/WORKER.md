# Worker: Qwen3-Coder on the local server
Endpoint: qwen-3-coder
Called: run `python modules/_entries/e_agent_worker.py dispatch --worker qwen` with the task file path
Stamp: model = Qwen3-Coder-480B; tools = agent-worker tools v3; boundary = allow list in the tool adapter; gets = the system text in the adapter
Stamp: model = Qwen3-Coder-480B; tools = agent-worker tools v3; boundary = allow list in the tool adapter; gets = the system text in the adapter
Probed: 2026-11-30, by run 20261130-1015

## Standing instructions
One file per task, stated by path.

## What it can do
### It carries a task that touches one file to the end
Evidence: 2 of 3 runs; conditions: a task naming one file and its test; runs: 20261120-0905, 20261130-1015
Lead action: dispatch the one-file task without a plan review.
Last confirmed: 2026-11-30, by run 20261130-1015

## What it must be told
Unknown. No run has shown it yet.

## What must not be trusted alone
Unknown. No run has shown it yet.
