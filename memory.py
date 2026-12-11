"""Command line for agent-repo-memory.

Usage:
  python memory.py analyse <logdir> [--json]
  python memory.py learn <logdir> [--out .agent-facts.md]
  python memory.py report <logdir> [--json]

<logdir> is a folder of coding-agent session logs in Claude Code JSONL
format, for example ~/.claude/projects/<project>/ or examples/sessions.
Read-only on the logs; the only file written is the facts file from learn.
"""

import argparse
import json
import sys

from cost import session_cost, summarise
from facts import extract_facts, render_facts
from loops import find_loops
from sessions import load_sessions


def cmd_analyse(args):
    sessions = load_sessions(args.logdir)
    rows = []
    for s in sessions:
        rows.append({
            "session": s.id,
            "tool_calls": len(s.tool_calls),
            "errors": len(s.errors),
            "total_tokens": s.total_tokens,
            "estimated_cost_usd": round(session_cost(s), 4),
            "loops": find_loops(s),
        })
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    for row in rows:
        print("%s: %d tool calls, %d errors, %d tokens, $%.4f" % (
            row["session"], row["tool_calls"], row["errors"],
            row["total_tokens"], row["estimated_cost_usd"]))
        for loop in row["loops"]:
            print("  LOOP: %s %s failed %d times" % (
                loop["tool"], loop["input"], loop["repeats"]))
    return 0


def cmd_learn(args):
    sessions = load_sessions(args.logdir)
    facts = extract_facts(sessions)
    if not facts:
        print("no facts confirmed by 2+ sessions yet "
              "(%d sessions read)" % len(sessions))
        return 0
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(render_facts(facts))
    for fact in facts:
        print("- %s (confirmed in %d sessions)"
              % (fact["text"], fact["sessions"]))
    print("wrote %s" % args.out)
    return 0


def cmd_report(args):
    summary = summarise(load_sessions(args.logdir))
    if args.json:
        print(json.dumps(summary, indent=2))
        return 0
    print("sessions: %(sessions)d" % summary)
    print("tool calls: %(tool_calls)d (%(errors)d errors)" % summary)
    print("tokens: %(total_tokens)d total "
          "(%(input_tokens)d in, %(output_tokens)d out, "
          "%(cache_read_tokens)d cache read, "
          "%(cache_write_tokens)d cache write)" % summary)
    print("estimated cost: $%(estimated_cost_usd).4f" % summary)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="agent-repo-memory: learn from past agent sessions")
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("analyse")
    a.add_argument("logdir")
    a.add_argument("--json", action="store_true")
    l = sub.add_parser("learn")
    l.add_argument("logdir")
    l.add_argument("--out", default=".agent-facts.md")
    r = sub.add_parser("report")
    r.add_argument("logdir")
    r.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    handler = {"analyse": cmd_analyse, "learn": cmd_learn,
               "report": cmd_report}[args.command]
    try:
        return handler(args)
    except (OSError, ValueError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
