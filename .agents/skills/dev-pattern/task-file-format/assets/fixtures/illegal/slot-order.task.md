# Task: Add the colour-blind palette to the chart legend
Repository: .

## What you are and may touch
You work for the main agent that dispatched you. Read anything under the chart module. Edit only the legend file and its test.

## Where the truth is
`spec.md` - the palette the config key is named by.

## The change and why
The legend's five near-identical blues cannot be told apart by a reader with deuteranopia; read the palette from the instance config.

## Design latitude and boundaries
You choose how the key is parsed. Out of scope: axes, grid, fonts, new dependencies.

## Done means
The legend test suite passes; the main agent runs it after landing.

## When blocked
Report the two config key names as numbered points instead of picking one.

## What to send back
The result, the list of files changed, and any API relied on but not confirmed.
