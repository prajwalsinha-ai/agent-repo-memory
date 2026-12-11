"""Loop guard: spot turns stuck repeating the same failing tool call.

TokenEconomizer asks a judge model whether a stuck turn should be
redirected. This is the rule-based core: the same tool call, with the
same input, erroring again and again in one session is a loop, and every
repeat is tokens spent learning nothing new.
"""

import json
from collections import Counter

MIN_REPEATS = 3


def find_loops(session, min_repeats=MIN_REPEATS):
    """Identical erroring calls repeated at least `min_repeats` times."""
    counts = Counter()
    for call in session.tool_calls:
        if call.is_error:
            key = (call.name, json.dumps(call.input, sort_keys=True))
            counts[key] += 1
    return [{"tool": name, "input": inp, "repeats": n}
            for (name, inp), n in sorted(counts.items())
            if n >= min_repeats]
