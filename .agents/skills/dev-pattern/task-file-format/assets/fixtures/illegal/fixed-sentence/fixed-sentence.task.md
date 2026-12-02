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
You choose how the key is parsed. Out of scope: axes, grid, fonts, new dependencies.

## Done means
The legend test suite passes; the main agent runs it after landing. Nothing else changes: no file outside the chart module is touched, and the legend keeps its three default colours.

## When blocked
If something stops you, ask the main agent instead of guessing which of the two config key names is right, and keep going with the rest of the task.

## What to send back
The result, the list of files changed, and any API relied on but not confirmed. Any requirement you did not meet, named.
