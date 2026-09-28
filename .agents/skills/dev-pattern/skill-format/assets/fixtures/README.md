# Fixture skills tree for the skills-format gate

A fake skills tree whose skill files each break one rule on purpose. They are stored as `SKILL.md.fixture`, not `SKILL.md`, because harnesses scan everything under `.agents/skills/` for files named `SKILL.md` and would offer these broken ones to agents as real skills.

To run the gate on them by hand, copy the tree somewhere temporary, rename each file to `SKILL.md`, and point the gate at the copy as if it were the tree root:

```
cp -r .agents/skills/dev-pattern/skill-format/assets/fixtures/broken /tmp/broken-skills
find /tmp/broken-skills -name SKILL.md.fixture -execdir mv {} SKILL.md \;
python3 .agents/skills/dev-pattern/skill-format/scripts/check_skill.py /tmp/broken-skills
```

`run_gate_tests.py` does exactly this. Every file here must produce a violation; if this tree ever comes back clean, the gate has stopped checking something it claims to check.
