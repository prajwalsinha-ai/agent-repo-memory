# agent-repo-memory

Coding agents keep rediscovering the same facts about your repo: the test command that actually works here, the build step that must run first, the script that does not exist. Every rediscovery costs tokens. This tool reads past session logs, learns those facts once, and writes a small facts file the next session loads at start.

Inspired by Microsoft Research's TokenEconomizer and its micro-skills mechanism. This is an original, rule-based take on the core idea: no model calls, no API key, standard library only.

## How it works

```
past sessions (JSONL logs)
        |
  sessions.py   parse tool calls, errors and token usage
  facts.py      a command failed, a wrapped form worked -> a fact,
                kept only once 2+ sessions confirm it
  loops.py      same failing call repeated -> stuck loop, flagged
  cost.py       session cost with cache pricing, the way it is billed
        |
  .agent-facts.md   loaded at the start of the next session
```

Example: two sessions both fail on `pytest -q` (command not found) and succeed with `python -m pytest -q`. The learned fact:

```
- Use `python -m pytest -q` instead of `pytest -q` in this repo. (confirmed in 2 sessions)
```

The next session starts knowing it, instead of paying to rediscover it.

## Usage

```bash
python memory.py analyse examples/sessions          # per-session calls, errors, loops, cost
python memory.py learn examples/sessions            # write .agent-facts.md
python memory.py report examples/sessions           # token and cost totals
python memory.py report ~/.claude/projects/<project> --json
```

Point it at a real Claude Code log folder (`~/.claude/projects/<project>/`) to learn from your own sessions. It is read-only on the logs; the only file written is the facts file.

## Safety

- No model calls and no network. Everything is local log analysis.
- Facts need confirmation from at least two sessions, so one odd session cannot teach the agent something wrong.
- Malformed log lines are skipped, never fatal.

## Tests

```bash
python -m pytest test_memory.py -v
```

## Next steps

- Model-proposed facts: a judge reviews recent sessions every few runs and proposes facts rules cannot see.
- Tool pruning: report tools that are loaded every session but never called.
- Loop guard hook: warn live when a turn repeats a failing call, not just in the report.
