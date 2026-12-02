# Task (web research): What do charting libraries do for colour-blind readers?
Repository: .
Worker: qwen-agent-worker

## What you are and may touch
You work for the main agent that dispatched you. Read anything under the chart module and the instance config folder.

## The change and why
The legend draws five near-identical blues; the main agent wants to know what other charting libraries do before it writes the palette brief.

## Where the truth is
The chart module's legend file - the five colours in use today.

## Design latitude and boundaries
You choose which libraries to look at. Out of scope: any change to this repository.

## Done means
A short list of the techniques found, each with the library it was found in. Nothing else changes: no file outside the chart module is touched, and the legend keeps its three default colours.

## When blocked
If the check cannot pass without a change this task did not ask for, or two requirements contradict each other, call report_problem with both quoted, and stop. Never resolve a contradiction yourself.

## What to send back
The list, and any source you could not confirm. Any requirement you did not meet, named.
