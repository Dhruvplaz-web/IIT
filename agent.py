"""Base anticipatory shopping agent (no early commits).

Python 3.9 compatible, standard library only. Never reads dev.jsonl or
catalogue.csv at runtime; looks up products exclusively via self.tools.search.
"""
from typing import Callable, Dict, FrozenSet, List, Optional, Tuple

import commit_policy
from parsing import Tracker

CONFIG = {
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
    "search_k": 3,
}


class Agent:
    """Word-by-word filter-tracking shopping agent."""

    def __init__(self, tools, tracker_factory: Callable[[], Tracker] = Tracker) -> None:
        self.tools = tools
        self.tracker_factory = tracker_factory
        self.search_cache: Dict[FrozenSet[Tuple[str, object]], List[dict]] = {}
        self.tracker: Optional[Tracker] = None
        self.words: List[str] = []
        self.searches_used: int = 0

    def start(self, request_id: str) -> None:
        """Reset per-request tracker, word buffer, and search cache."""
        _ = request_id
        self.tracker = self.tracker_factory()
        self.words = []
        self.searches_used = 0
        self.search_cache = {}

    def _extract_filters(self, state: dict) -> Tuple[Dict[str, object], float]:
        slots = state["slots"]
        filters: Dict[str, object] = {}
        confs: List[float] = []
        for k in CONFIG["slot_keys"]:
            val, conf = slots[k]
            filters[k] = val
            if val is not None:
                confs.append(conf)
        min_conf = min(confs) if confs else 0.0
        return filters, min_conf

    def observe(self, word: str) -> Optional[dict]:
        """Update tracker on one incoming word; never searches or commits early."""
        assert self.tracker is not None
        self.words.append(word)
        state = self.tracker.update(word)
        _action = commit_policy.decide(state, len(self.words), self.searches_used)
        filters, min_conf = self._extract_filters(state)
        return {"filters": filters, "confidence": min_conf}

    def _cached_search(self, query: str, filters: Dict[str, object]) -> List[dict]:
        active = {k: v for k, v in filters.items() if v is not None}
        key = frozenset(active.items())
        if key in self.search_cache:
            return self.search_cache[key]
        hits = self.tools.search(query, active, k=CONFIG["search_k"])
        self.searches_used += 1
        self.search_cache[key] = hits
        return hits

    def finish(self) -> Optional[str]:
        """Search with finalized filters; relax least-confident slot on zero hits."""
        assert self.tracker is not None
        state = self.tracker.finalize()
        slots = state["slots"]
        query = " ".join(self.words)

        active_items: List[Tuple[str, object, float]] = [
            (k, slots[k][0], slots[k][1])
            for k in CONFIG["slot_keys"]
            if slots[k][0] is not None
        ]
        filters: Dict[str, object] = {k: v for k, v, _c in active_items}

        hits = self._cached_search(query, filters)
        if hits:
            return hits[0]["product_id"]

        # Relax least confident slots first (drop one at a time, then cumulatively).
        ordered_by_conf = sorted(active_items, key=lambda item: (item[2], item[0]))
        for drop_key, _val, _conf in ordered_by_conf:
            relaxed = {k: v for k, v in filters.items() if k != drop_key}
            hits = self._cached_search(query, relaxed)
            if hits:
                return hits[0]["product_id"]

        cumulative = dict(filters)
        for drop_key, _val, _conf in ordered_by_conf:
            cumulative.pop(drop_key, None)
            hits = self._cached_search(query, cumulative)
            if hits:
                return hits[0]["product_id"]

        return None
