"""Risk-gated commit decision policy for anticipatory commerce.

Python 3.9 compatible, standard library only. Never reads dev.jsonl or test data.
"""
import math
from typing import Dict, List, Optional, Set, Tuple

import lexicon

CONFIG: Dict[str, object] = {
    # Phase 3 mechanical selection: no config achieved 0 wrong commits on both
    # tune (synth+even dev) and val (odd dev), so early commit is disabled.
    "ENABLE_EARLY_COMMIT": False,
    "QUIET_DELAY": 5,
    "MIN_SLOTS_FILLED": 3,
    "MAX_SEARCHES": 3,
    "MAX_WASTED_SEARCHES_PER_REQUEST": 2,
    "MAX_COMMITS_PER_REQUEST": 1,
    "USE_PRIORS": True,
    "PRIOR_MAX_WITH_PRICE": 8,
    "MIN_CONFIDENCE": 0.85,
    "USE_RISK_MODEL": False,
    "RISK_VETO_THRESHOLD": 0.50,
    "BLOCK_MARKER_PREFIX": False,
    "BLOCK_OPEN_CLAUSE_TAIL": False,
    "BLOCK_CONDITIONAL_TAIL": False,
    "CONDITIONAL_TAILS": (("if", "you"), ("if", "u"), ("in", "case")),
    "OPEN_CLAUSE_TOKENS": (
        "i", "if", "for", "and", "but", "or", "also", "with", "to",
        "aur", "ya", "bhi", "agar", "lekin", "magar", "liye", "saath", "sath", "ke", "ko",
    ),
}

_MARKER_PREFIXES: Set[Tuple[str, ...]] = set()
for _phrase in list(lexicon.CORRECTION_MARKERS) + list(lexicon.LATE_CONSTRAINT_MARKERS):
    _toks = tuple(" ".join(_phrase.lower().split()).split())
    for _k in range(1, len(_toks)):
        _MARKER_PREFIXES.add(_toks[:_k])

RISK_FEATURE_NAMES: List[str] = [
    "position_norm",
    "filled_slots_norm",
    "recent_correction",
    "words_since_change_norm",
    "last_token_revisable",
    "cue_or_number_open",
    "trailing_hedge",
    "min_conf",
    "mean_conf",
]


def extract_risk_features(state: dict, position: int) -> List[float]:
    """Compute fixed-order normalized risk features from tracker state and position."""
    slots = state["slots"]
    confs = [float(c) for v, c in slots.values() if v is not None]
    filled = len(confs)
    min_conf = min(confs) if confs else 0.0
    mean_conf = (sum(confs) / filled) if filled else 0.0
    return [
        min(float(position), 25.0) / 25.0,
        float(filled) / 5.0,
        1.0 if state.get("recent_correction") else 0.0,
        min(float(state.get("words_since_change", 0)), 10.0) / 10.0,
        1.0 if state.get("last_token_revisable") else 0.0,
        1.0 if (state.get("number_open") or state.get("cue_pending")) else 0.0,
        1.0 if state.get("trailing_hedge") else 0.0,
        min_conf,
        mean_conf,
    ]


def score_risk(model: dict, state: dict, position: int) -> Optional[float]:
    """Predict probability that the request will still be revised after this prefix."""
    weights = model.get("weights")
    if not weights:
        return None
    feats = extract_risk_features(state, position)
    z = float(model.get("bias", 0.0)) + sum(float(w) * x for w, x in zip(weights, feats))
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def product_consistent_with_slots(product: dict, slots: dict) -> bool:
    """Verify that a candidate product satisfies every currently active slot."""
    for field in ("category", "colour", "size", "brand"):
        val, _conf = slots[field]
        if val is not None:
            if str(product.get(field, "")).strip().lower() != str(val).strip().lower():
                return False
    max_price, _pconf = slots["max_price"]
    if max_price is not None:
        if int(product.get("price", 0)) > int(max_price):
            return False
    return True


def _prior_allows_search(state: dict) -> bool:
    if not CONFIG["USE_PRIORS"]:
        return True
    prior_count: Optional[int] = state.get("prior_count")
    if prior_count is None:
        return True
    has_price = state["slots"]["max_price"][0] is not None
    if has_price:
        return 1 <= prior_count <= int(CONFIG["PRIOR_MAX_WITH_PRICE"])
    return prior_count == 1


def decide(state: dict, position: int, searches_used: int) -> str:
    """Decide whether to 'wait', 'search', or 'commit' at the current stream position.

    Returns 'commit' only when ALL safety gates pass:
      (a) number_open is False
      (b) recent_correction is False and words_since_change >= QUIET_DELAY
      (c) unit words and price phrases are complete (cue_pending is False)
      (d) a cached, counted search returned exactly 1 product
      (e) the candidate product is consistent with all current slots
      (f) searches_used < MAX_SEARCHES
      (g) no trailing hedge pending (trailing_hedge is False)
    """
    _ = position
    if not CONFIG["ENABLE_EARLY_COMMIT"]:
        return "wait"

    # (a) No open growing number
    if state.get("number_open", False):
        return "wait"

    # (b) No recent correction & quiet delay met
    if state.get("recent_correction", False):
        return "wait"
    if int(state.get("words_since_change", 0)) < int(CONFIG["QUIET_DELAY"]):
        return "wait"

    # (c) Unit and price cues must not be dangling
    if state.get("cue_pending", False):
        return "wait"

    # (g) No trailing hedge / dangling conjunction
    if state.get("trailing_hedge", False):
        return "wait"

    tail_tokens = tuple(state.get("tail_tokens") or ())
    if CONFIG["BLOCK_MARKER_PREFIX"] and tail_tokens:
        max_k = min(3, len(tail_tokens))
        for k in range(1, max_k + 1):
            if tail_tokens[-k:] in _MARKER_PREFIXES:
                return "wait"

    if CONFIG["BLOCK_OPEN_CLAUSE_TAIL"] and tail_tokens:
        if tail_tokens[-1] in CONFIG["OPEN_CLAUSE_TOKENS"]:
            return "wait"

    if CONFIG["BLOCK_CONDITIONAL_TAIL"] and len(tail_tokens) >= 2:
        if tail_tokens[-2:] in CONFIG["CONDITIONAL_TAILS"]:
            return "wait"

    slots = state["slots"]
    filled = [(k, v, c) for k, (v, c) in slots.items() if v is not None]
    if len(filled) < int(CONFIG["MIN_SLOTS_FILLED"]):
        return "wait"

    min_conf = min(c for _k, _v, c in filled)
    if min_conf < float(CONFIG["MIN_CONFIDENCE"]):
        return "wait"

    # Pre-search vetoes: never trigger a speculative search on a risk-vetoed prefix.
    if CONFIG["USE_RISK_MODEL"]:
        risk_prob = state.get("risk_prob")
        if risk_prob is not None and float(risk_prob) >= float(CONFIG["RISK_VETO_THRESHOLD"]):
            return "wait"

    cached_hits = state.get("cached_hits")
    max_wasted = int(CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"])
    max_total_searches = min(int(CONFIG["MAX_SEARCHES"]), 1 + max_wasted)
    if searches_used >= max_total_searches:
        return "wait"

    if cached_hits is None:
        # Stop early searches once the wasted-search budget is spent; finish()
        # still performs the final check if needed.
        max_early_searches = min(max_wasted, max(0, max_total_searches - 1))
        if (
            searches_used < max_early_searches
            and state.get("slots_changed_since_search", True)
            and _prior_allows_search(state)
        ):
            return "search"
        return "wait"

    # (d) Exact uniqueness from counted search
    if len(cached_hits) != 1:
        return "wait"

    # (e) Product matches every active slot
    if not product_consistent_with_slots(cached_hits[0], slots):
        return "wait"

    return "commit"
