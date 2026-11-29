"""Commit decision policy for anticipatory commerce.

Stub implementation for the base phase: always waits until finish().
Python 3.9 compatible, standard library only.
"""
from typing import Dict

CONFIG: Dict[str, float] = {
    "min_confidence": 0.90,
    "min_filled_slots": 3,
    "max_early_searches": 2,
}


def decide(state: dict, position: int, searches_used: int) -> str:
    """Decide whether to 'wait', 'search', or 'commit' at the current stream position.

    This stub always returns 'wait'. In the next phase it will implement a
    risk-priced commit gate that weighs expected earliness gain against the
    1.0x wrong-commit penalty, gating on state['number_open'],
    state['recent_correction'], slot confidences, and unique search hits.
    """
    _ = (state, position, searches_used)
    return "wait"
