"""Parse coding-agent session logs (Claude Code JSONL format).

Each line of a session file is one JSON event. We pull out what the saver
needs: tool calls, tool results (success or error), token usage and the
working directory. Unknown or malformed lines are skipped, never fatal, so
a log format change degrades the report instead of crashing it.
"""

import json
import os
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    input: dict
    result: str = ""
    is_error: bool = False


@dataclass
class Session:
    id: str
    path: str
    cwd: str = ""
    tool_calls: list = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0

    @property
    def total_tokens(self):
        return (self.input_tokens + self.output_tokens
                + self.cache_read_tokens + self.cache_write_tokens)

    @property
    def errors(self):
        return [c for c in self.tool_calls if c.is_error]


def parse_session(path):
    session = Session(id=os.path.splitext(os.path.basename(path))[0],
                      path=path)
    pending = {}  # tool_use_id -> ToolCall
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not session.cwd and event.get("cwd"):
                session.cwd = event["cwd"]
            if event.get("sessionId"):
                session.id = event["sessionId"]
            message = event.get("message") or {}
            usage = message.get("usage") or {}
            session.input_tokens += usage.get("input_tokens", 0)
            session.output_tokens += usage.get("output_tokens", 0)
            session.cache_read_tokens += usage.get(
                "cache_read_input_tokens", 0)
            session.cache_write_tokens += usage.get(
                "cache_creation_input_tokens", 0)
            content = message.get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    call = ToolCall(name=block.get("name", "?"),
                                    input=block.get("input") or {})
                    session.tool_calls.append(call)
                    if block.get("id"):
                        pending[block["id"]] = call
                elif block.get("type") == "tool_result":
                    call = pending.get(block.get("tool_use_id"))
                    if call is None:
                        continue
                    call.is_error = bool(block.get("is_error"))
                    result = block.get("content")
                    if isinstance(result, list):
                        result = " ".join(
                            b.get("text", "") for b in result
                            if isinstance(b, dict))
                    call.result = str(result or "")[:2000]
    return session


def load_sessions(logdir):
    """Every .jsonl session in a directory, oldest name first."""
    sessions = []
    for name in sorted(os.listdir(logdir)):
        if name.endswith(".jsonl"):
            sessions.append(parse_session(os.path.join(logdir, name)))
    return sessions
