# Task: Add the colour-blind palette to the chart legend
Repository: .

## What you are and may touch
You work for the main agent that dispatched you. Read anything under `modules/m_chart/` and `project/config/`. Edit only `legend.py` inside the chart module and its test file. A read or an edit you are refused: report the refusal with its path, and carry on with the rest of the task.

## The change and why
The legend draws its five series in five near-identical blues, so a reader with deuteranopia cannot tell series two from series three. Today the palette is a hard-coded list in the legend file; the change is to read it from the instance config, with the current blues as the default.

## Where the truth is
`spec.md` - the palette the config key is named by, and the default order.
`spec.md:12` - the same file read at the line that fixes the default.
The chart module's charter - the rule that says a colour list is config, never code.

## Design latitude and boundaries
Decide for yourself how the config key is parsed and where the default lives, so long as the default reproduces today's five blues. Out of scope: any change to the axes, the grid, the fonts, and any new dependency. Edit only the legend file and its test.

## Done means
The legend test suite passes, and the chart module's README names the six config keys a reader can set. The main agent runs the check after landing the change.

## When blocked
If the config key named in `spec.md` is not the one the config reader exposes, stop and report the two names as numbered points; do not pick one yourself.

## What to send back
One line stating the result by your own check, the diff as a list of files with one line each, and the config key names you relied on. Name any API you relied on that you could not confirm, in its own line headed `Unconfirmed:`, rather than writing around it.
