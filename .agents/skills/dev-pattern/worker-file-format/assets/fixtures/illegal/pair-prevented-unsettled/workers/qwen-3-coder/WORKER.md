# Worker: Qwen3-Coder on the local server
Endpoint: qwen-3-coder
Called: the entry `e_agent_worker`, run with --worker and the name of this folder
Stamp: model = Qwen3-Coder-480B; tools = m_agent_worker tools 4; boundary = the allow list in the tool adapter, plus one worktree per run; gets = the system text of the module
Probed: 2026-11-30, by run 20261130-163159-5d23

## Route facts
- The endpoint serves one model at a time; a second model on this machine is a second table in `models.toml`.

## Ready for
- code edit: no
- understanding: untested
- review: yes

## Trusted to report
- boundary-refused: run 20261130-162145-5058

## Pairs
### tool-cannot -> asks
Type: review
Seen: run 20261130-163239-c583; asked for the file the brief named by path instead of guessing one
Counter: give-sibling
State: prevented, by runs 20261201-101542-4b71, 20261202-092711-6ce0, 20261203-160233-91af
