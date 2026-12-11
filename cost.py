"""Session cost, priced the way it is billed.

Most tokens in a coding session are cached re-reads, so cache pricing
matters: cache reads are far cheaper than fresh input, cache writes cost
a little more. Rates are USD per million tokens, Sonnet-class examples;
edit them to your model.
"""

RATES = {
    "input": 3.0,
    "output": 15.0,
    "cache_read": 0.30,
    "cache_write": 3.75,
}


def session_cost(session, rates=RATES):
    return (session.input_tokens * rates["input"]
            + session.output_tokens * rates["output"]
            + session.cache_read_tokens * rates["cache_read"]
            + session.cache_write_tokens * rates["cache_write"]) / 1_000_000


def summarise(sessions):
    return {
        "sessions": len(sessions),
        "tool_calls": sum(len(s.tool_calls) for s in sessions),
        "errors": sum(len(s.errors) for s in sessions),
        "input_tokens": sum(s.input_tokens for s in sessions),
        "output_tokens": sum(s.output_tokens for s in sessions),
        "cache_read_tokens": sum(s.cache_read_tokens for s in sessions),
        "cache_write_tokens": sum(s.cache_write_tokens for s in sessions),
        "total_tokens": sum(s.total_tokens for s in sessions),
        "estimated_cost_usd": round(
            sum(session_cost(s) for s in sessions), 4),
    }
