"""Tests for agent-repo-memory. Offline, on the synthetic example logs."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cost import session_cost, summarise
from facts import extract_facts, render_facts
from loops import find_loops
from memory import main
from sessions import load_sessions, parse_session

REPO = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(REPO, "examples", "sessions")


def test_parse_session_extracts_calls_errors_usage():
    s = parse_session(os.path.join(EXAMPLES, "session-1.jsonl"))
    assert len(s.tool_calls) == 2
    assert s.tool_calls[0].is_error
    assert not s.tool_calls[1].is_error
    assert s.input_tokens == 12000
    assert s.cache_read_tokens == 40000


def test_malformed_lines_skipped(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text("not json\n\n{\"type\": \"user\"}\n")
    s = parse_session(str(path))
    assert s.tool_calls == []
    assert s.total_tokens == 0


def test_fact_needs_two_sessions():
    one = [parse_session(os.path.join(EXAMPLES, "session-1.jsonl"))]
    assert extract_facts(one) == []
    sessions = load_sessions(EXAMPLES)
    facts = extract_facts(sessions)
    assert len(facts) == 1
    assert "python -m pytest -q" in facts[0]["text"]
    assert "instead of `pytest -q`" in facts[0]["text"]
    assert facts[0]["sessions"] == 2


def test_render_facts_mentions_confirmation():
    text = render_facts([{"text": "Use `x` instead of `y` in this repo.",
                          "sessions": 3}])
    assert "confirmed in 3 sessions" in text


def test_loop_detection():
    s = parse_session(os.path.join(EXAMPLES, "session-3.jsonl"))
    loops = find_loops(s)
    assert len(loops) == 1
    assert loops[0]["repeats"] == 4
    clean = parse_session(os.path.join(EXAMPLES, "session-1.jsonl"))
    assert find_loops(clean) == []


def test_cost_uses_cache_pricing():
    sessions = load_sessions(EXAMPLES)
    summary = summarise(sessions)
    assert summary["sessions"] == 3
    assert summary["total_tokens"] == sum(s.total_tokens for s in sessions)
    assert summary["estimated_cost_usd"] > 0
    # cache reads are cheaper than the same tokens as fresh input
    s = sessions[0]
    assert session_cost(s) < (
        (s.input_tokens + s.cache_read_tokens) * 3.0
        + s.output_tokens * 15.0) / 1_000_000


def test_cli_learn_writes_facts(tmp_path, capsys):
    out = tmp_path / "facts.md"
    assert main(["learn", EXAMPLES, "--out", str(out)]) == 0
    assert "python -m pytest" in out.read_text()
    assert "confirmed in 2 sessions" in capsys.readouterr().out


def test_cli_report_json(capsys):
    assert main(["report", EXAMPLES, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["sessions"] == 3
    assert data["errors"] == 6
