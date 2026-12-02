# Task (code edit): Add the colour-blind palette to the chart legend
Repository: .
Worker: qwen-agent-worker

## What you are and may touch
You work for the main agent that dispatched you. Read anything under the chart module and the instance config folder. Edit only the legend file in the chart module and its test file. A read or an edit you are refused: report the refusal with its path, and carry on with the rest of the task.

## The change and why
The legend draws its five series in five near-identical blues, so a reader with deuteranopia cannot tell series two from series three. Today the palette is a hard-coded list in the legend file; the change is to read it from the instance config, with the current blues as the default.

## Where the truth is
`spec.md` - the palette the config key is named by, and the default order.
`spec.md:3` - the same file read at the line that names the config key.
The chart module's charter - the rule that says a colour list is config, never code.

## Design latitude and boundaries
Decide for yourself how the config key is parsed and where the default lives, so long as the default reproduces today's five blues. Out of scope: any change to the axes, the grid, the fonts, and any new dependency. Edit only the legend file and its test.

## Done means
The legend test suite fails today and passes when the change is right; the chart module's suite must still pass. The main agent runs both after landing the change. Nothing else changes: no file outside the chart module is touched, and the legend keeps its three default colours.

## When blocked
If the config key named in `spec.md` is not the one the config reader exposes, stop: the two names are a contradiction, and picking one silently writes the wrong key into the config. If the check cannot pass without a change this task did not ask for, or two requirements contradict each other, call report_problem with both quoted, and stop. Never resolve a contradiction yourself.

## What to send back
One line stating the result of your own check, the diff as a list of files with one line each, and the config key names you relied on. Name any API you relied on that you could not confirm, in its own line headed `Unconfirmed:`, rather than writing around it. Any requirement you did not meet, named.
