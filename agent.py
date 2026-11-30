"""Anticipatory shopping agent with risk-gated early search & commit.

Python 3.9 compatible, standard library only. Never reads dev.jsonl or
test data at runtime; looks up products exclusively via self.tools.search.
"""
import json
import logging
from pathlib import Path
from typing import Callable, Dict, FrozenSet, List, Optional, Tuple

import commit_policy
from parsing import Tracker

ROOT = Path(__file__).resolve().parent
logger = logging.getLogger("anticipatory_agent")

CONFIG = {
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
    "prior_fields": ("category", "colour", "size", "brand"),
    "priors_path": ROOT / "priors.json",
    "risk_model_path": ROOT / "risk_model.json",
    "search_k": 3,
}


def _load_json_dict(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _prior_key(filters: Dict[str, object]) -> str:
    parts = []
    for k in CONFIG["prior_fields"]:
        val = filters.get(k)
        if val is not None and str(val).strip() != "":
            parts.append(f"{k}={str(val).strip().lower()}")
    return "|".join(parts)


class Agent:
    """Streaming filter-tracking shopping agent with gated early commit."""

    def __init__(self, tools, tracker_factory: Callable[[], Tracker] = Tracker) -> None:
        self.tools = tools
        self.tracker_factory = tracker_factory
        self.priors: Dict[str, int] = _load_json_dict(CONFIG["priors_path"])
        self.risk_model: dict = _load_json_dict(CONFIG["risk_model_path"])
        self.search_cache: Dict[
            Tuple[Tuple[str, ...], FrozenSet[Tuple[str, object]]], List[dict]
        ] = {}
        self.tracker: Optional[Tracker] = None
        self.request_id: str = ""
        self.words: List[str] = []
        self.query_tokens: List[str] = []
        self._searched_token_lens: set = set()
        self.searches_used: int = 0
        self.last_searched_key: Optional[FrozenSet[Tuple[str, object]]] = None
        self.committed_id: Optional[str] = None
        self._committed_filters: Optional[Dict[str, object]] = None
        self.correction_since_commit: bool = False
        self.safe_disable_early_commit: bool = False
        self.commit_traces: List[str] = []

    def start(self, request_id: str) -> None:
        """Reset per-request tracker, word buffer, and search cache."""
        self.request_id = str(request_id)
        self.tracker = self.tracker_factory()
        self.words = []
        self.query_tokens = []
        self._searched_token_lens = set()
        self.searches_used = 0
        self.search_cache = {}
        self.last_searched_key = None
        self.committed_id = None
        self._committed_filters = None
        self.correction_since_commit = False
        self.safe_disable_early_commit = False
        self.commit_traces = []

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

    def _lookup_prior(self, filters: Dict[str, object]) -> Optional[int]:
        if not self.priors:
            return None
        key = _prior_key(filters)
        if not key:
            return None
        return self.priors.get(key, 0)

    def _cached_search(self, query: str, filters: Dict[str, object]) -> List[dict]:
        active = {k: v for k, v in filters.items() if v is not None}
        filter_key = frozenset(active.items())
        self.last_searched_key = filter_key
        q_tokens = tuple(w.lower() for w in query.split() if w)
        key = (q_tokens, filter_key)
        if key in self.search_cache:
            return self.search_cache[key]
        hits = self.tools.search(query, active, k=CONFIG["search_k"])
        self.searches_used += 1
        self.search_cache[key] = hits
        self._searched_token_lens.add(len(q_tokens))
        return hits

    def _build_decision_state(self, state: dict, filters: Dict[str, object], pos: int = 0) -> dict:
        active = {k: v for k, v in filters.items() if v is not None}
        filter_key = frozenset(active.items())
        d_state = dict(state)
        d_state["tail_tokens"] = tuple(state.get("tail_tokens") or ())
        d_state["prior_count"] = self._lookup_prior(active)
        d_state["slots_changed_since_search"] = filter_key != self.last_searched_key
        if self.search_cache and len(self.query_tokens) in self._searched_token_lens:
            d_state["cached_hits"] = self.search_cache.get((tuple(self.query_tokens), filter_key))
        else:
            d_state["cached_hits"] = None
        if commit_policy.CONFIG.get("USE_RISK_MODEL") and self.risk_model:
            d_state["risk_prob"] = commit_policy.score_risk(self.risk_model, state, pos)
        return d_state

    def observe(self, word: str) -> Optional[dict]:
        """Update tracker on one word and consult commit_policy for search/commit."""
        try:
            if self.tracker is None:
                self.tracker = self.tracker_factory()
            word_str = "" if word is None else str(word)
            self.words.append(word_str)
            if word_str:
                self.query_tokens.extend(w.lower() for w in word_str.split() if w)
            pos = len(self.words)
            state = self.tracker.update(word_str)
            filters, min_conf = self._extract_filters(state)

            if self.safe_disable_early_commit:
                return {"filters": filters, "confidence": min_conf}

            if self.committed_id is not None and state.get("recent_correction"):
                if not self.correction_since_commit:
                    self.correction_since_commit = True
                    logger.warning(
                        "POST-COMMIT CORRECTION req=%s word=%d committed=%s token=%r",
                        self.request_id, pos, self.committed_id, word_str,
                    )

            d_state = self._build_decision_state(state, filters, pos)
            action = commit_policy.decide(d_state, pos, self.searches_used)

            max_wasted = int(commit_policy.CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"])
            if action == "search" and self.searches_used < max_wasted:
                query = " ".join(self.words)
                self._cached_search(query, filters)
                d_state = self._build_decision_state(state, filters, pos)
                action = commit_policy.decide(d_state, pos, self.searches_used)

            out: Dict[str, object] = {"filters": filters, "confidence": min_conf}

            if action == "commit":
                hits = d_state["cached_hits"] or []
                if len(hits) == 1:
                    pid = hits[0]["product_id"]
                    max_commits = int(commit_policy.CONFIG.get("MAX_COMMITS_PER_REQUEST", 1))
                    if max_commits <= 1:
                        allow_commit = self.committed_id is None
                    else:
                        allow_commit = self.committed_id is None or (
                            self.committed_id != pid and self.correction_since_commit
                        )
                    if allow_commit:
                        self.committed_id = pid
                        self._committed_filters = {
                            k: v for k, v in filters.items() if v is not None
                        }
                        self.correction_since_commit = False
                        trace = (
                            f"commit req={self.request_id} word={pos} pid={pid} "
                            f"candidates=1 quiet={state['words_since_change']} "
                            f"searches={self.searches_used}"
                        )
                        self.commit_traces.append(trace)
                        logger.info(trace)
                        out["commit"] = pid

            return out
        except Exception as exc:
            self.safe_disable_early_commit = True
            logger.exception("observe failed safely on req=%s: %s", self.request_id, exc)
            return None

    def finish(self) -> Optional[str]:
        """Re-verify the full request with finalized filters and return product_id."""
        if self.tracker is None:
            self.tracker = self.tracker_factory()
        query = " ".join(self.words)
        try:
            state = self.tracker.finalize()
            slots = state["slots"]
            active_items: List[Tuple[str, object, float]] = [
                (k, slots[k][0], slots[k][1])
                for k in CONFIG["slot_keys"]
                if slots[k][0] is not None
            ]
        except Exception as exc:
            logger.exception("tracker.finalize failed safely on req=%s: %s", self.request_id, exc)
            active_items = []

        filters: Dict[str, object] = {k: v for k, v, _c in active_items}

        if (
            self.committed_id is not None
            and not self.correction_since_commit
            and self._committed_filters == filters
        ):
            return self.committed_id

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
            if cumulative:
                hits = self._cached_search(query, cumulative)
                if hits:
                    return hits[0]["product_id"]

        # Explicit category-only fallback before dropping all filters.
        if "category" in filters:
            hits = self._cached_search(query, {"category": filters["category"]})
            if hits:
                return hits[0]["product_id"]

        if filters:
            hits = self._cached_search(query, {})
            if hits:
                return hits[0]["product_id"]

        return None
