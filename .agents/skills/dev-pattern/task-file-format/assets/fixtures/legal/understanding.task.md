# Task (understanding): Where does the chart legend get its palette today?
Repository: .
Worker: qwen-agent-worker

## What you are and may touch
You work for the main agent that dispatched you. Read anything under the chart module, the instance config folder, and the subagent-dispatch blueprint. You are read-only: you cannot edit, write or run anything.

## The question and why
Which file decides the colours the legend draws, and where does that file get them? The main agent is about to ask for a colour-blind palette and needs to know whether the change lands in code, in the instance config, or in both, before it writes the brief.

## Where the truth is
`spec.md` - the config key the palette is named by, and the default order.
`spec.md:6` - the line that states the default used when the key is absent.
The chart module's charter - the rule that says a colour list is config, never code.

## Out of scope
Do not propose the new palette, and do not judge whether five blues are too few; both are the main agent's decisions. Do not read the chart module's tests for behaviour the code does not show.

## What to send back
The answer in one paragraph, then the evidence as a list, then what the main agent has to decide before dispatching the change. Every claim carries a file and a line; anything you could not confirm is named.
