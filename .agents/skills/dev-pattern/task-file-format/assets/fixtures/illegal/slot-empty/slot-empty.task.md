# Task (code edit): Add the colour-blind palette to the chart legend
Repository: .
Worker: qwen-agent-worker

## What you are and may touch
You work for the main agent that dispatched you. Read the chart module; edit only the legend file and its test.

## The change and why
The legend's five near-identical blues cannot be told apart by a reader with deuteranopia; read the palette from the instance config, with today's blues as the default.

## Where the truth is
The legend test file, and the spec file that names the config key.

## Design latitude and boundaries

## Done means
The legend test suite fails today and passes when the change is right; the chart module's suite must still pass. The main agent runs both after landing the change. Nothing else changes: no file outside the chart module is touched, and the legend keeps its three default colours.

## When blocked
Ask which of the two config key names is right. If the check cannot pass without a change this task did not ask for, or two requirements contradict each other, call report_problem with both quoted, and stop. Never resolve a contradiction yourself.

## What to send back
The result, the list of files changed, and any API relied on but not confirmed. Any requirement you did not meet, named.
