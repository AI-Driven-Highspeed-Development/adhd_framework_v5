# Task: Add the colour-blind palette to the chart legend
Repository: ../does-not-exist

## What you are and may touch
You work for the main agent that dispatched you. Read anything under the chart module. Edit only the legend file and its test.

## The change and why
The legend's five near-identical blues cannot be told apart by a reader with deuteranopia; read the palette from the instance config.

## Where the truth is
The chart module's spec - the palette the config key is named by, and the default order. Its charter - the rule that a colour list is config, never code. Its legend test - the assertions that decide the change is right.

## Design latitude and boundaries
You choose how the key is parsed. Out of scope: axes, grid, fonts, new dependencies.

## Done means
The legend test suite passes; the main agent runs it after landing.

## When blocked
Report the two config key names as numbered points instead of picking one.

## What to send back
The result, the list of files changed, and any API relied on but not confirmed.
