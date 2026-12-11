"""Learn micro-skills: small repo facts from past sessions.

Rule-based, no model calls. The signal: a command that failed, then a
wrapped form of the same tool that worked later in the session, for
example `pytest` missing but `python -m pytest` fine. The working form
becomes a fact for the next session.

A fact is only kept once at least two sessions confirm it, the same
confirmation idea TokenEconomizer uses, so one odd session cannot teach
the agent something wrong.
"""

from collections import defaultdict

MIN_SESSIONS = 2
SHELL_TOOLS = {"Bash", "bash", "run_command", "terminal", "shell"}


def _shell_command(call):
    if call.name in SHELL_TOOLS:
        return (call.input.get("command") or "").strip()
    return ""


def _stem(command):
    parts = command.split()
    return parts[0] if parts else ""


def _is_wrapped_form(failed, worked):
    """True when `worked` runs the failed tool through a wrapper.

    `pytest -q` -> `python -m pytest -q`: the failed stem appears in the
    working command, and the working command starts with something else.
    `git status` -> `git diff` is not a wrapped form, just another command.
    """
    return (_stem(failed) in worked.split()
            and _stem(worked) != _stem(failed))


def extract_facts(sessions, min_sessions=MIN_SESSIONS):
    """Facts confirmed by at least `min_sessions` different sessions."""
    evidence = defaultdict(set)  # fact text -> {session ids}
    for session in sessions:
        calls = session.tool_calls
        for i, call in enumerate(calls):
            failed = _shell_command(call)
            if not failed or not call.is_error:
                continue
            for later in calls[i + 1:]:
                worked = _shell_command(later)
                if not worked or later.is_error:
                    continue
                if _is_wrapped_form(failed, worked):
                    fact = "Use `%s` instead of `%s` in this repo." % (
                        worked, failed)
                    evidence[fact].add(session.id)
                    break
    facts = [{"text": text, "sessions": len(ids)}
             for text, ids in evidence.items() if len(ids) >= min_sessions]
    return sorted(facts, key=lambda f: -f["sessions"])


def render_facts(facts):
    """The facts file the next session loads at start."""
    lines = [
        "# Repo facts learned from past sessions",
        "",
        "Load this at session start. Each fact was confirmed by more than",
        "one past session; drop any fact a later session contradicts.",
        "",
    ]
    for fact in facts:
        lines.append("- %s (confirmed in %d sessions)"
                     % (fact["text"], fact["sessions"]))
    return "\n".join(lines) + "\n"
