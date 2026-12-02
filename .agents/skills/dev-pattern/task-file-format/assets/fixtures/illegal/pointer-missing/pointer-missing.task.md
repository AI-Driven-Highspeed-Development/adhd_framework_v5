# Task (code edit): Add the colour-blind palette to the chart legend
Repository: .
Worker: qwen-agent-worker

## What you are and may touch
You work for the main agent that dispatched you. Read the chart module; edit only the legend file and its test.

## The change and why
The legend's five near-identical blues cannot be told apart by a reader with deuteranopia; read the palette from the instance config, with today's blues as the default.

## Where the truth is
`legend-palette-spec.md` - the palette the config key is named by, and the default order.

## Design latitude and boundaries
You choose how the key is parsed. Out of scope: axes, grid, fonts, new dependencies.

## Done means
The legend test suite passes; the main agent runs it after landing. Nothing else changes: no file outside the chart module is touched, and the legend keeps its three default colours.

## When blocked
Ask which of the two config key names is right. If the check cannot pass without a change this task did not ask for, or two requirements contradict each other, call report_problem with both quoted, and stop. Never resolve a contradiction yourself.

## What to send back
The result, the list of files changed, and any API relied on but not confirmed. Any requirement you did not meet, named.
