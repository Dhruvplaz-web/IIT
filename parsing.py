"""Streaming word-by-word filter tracker for anticipatory commerce.

Python 3.9 compatible, standard library only. Never reads dev.jsonl or test data.
"""
from difflib import SequenceMatcher
from functools import lru_cache
import math
import re
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

import lexicon

CONFIG = {
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
    "max_phrase_words": 4,
    "correction_window_words": 3,
    "price_cue_ttl_words": 5,
    "size_cue_ttl_words": 3,
    "post_cue_max_gap_words": 2,
    "fuzzy_min_len": 5,
    "fuzzy_max_len": 40,
    "fuzzy_min_ratio": 0.84,
    "conf_exact": 1.0,
    "conf_synonym": 0.9,
    "conf_size_bare": 0.85,
    "conf_fuzzy": 0.7,
    "min_plausible_price": 50,
    "max_number_digits": 12,
    "ENABLE_HYPHEN_SIZE_SPLIT": True,
    "ENABLE_EXTENDED_NEGATION": True,
    "extended_negation_phrases": ("skip", "without", "avoid"),
    "ENABLE_DAMERAU_FUZZY": True,
    "dl_fuzzy_min_len": 4,
    "dl_min_ratio": 0.80,
    "dl_margin": 0.05,
    "non_size_followers": {
        "year", "years", "yr", "yrs", "month", "months", "day", "days",
        "pair", "pairs", "piece", "pieces", "item", "items", "people", "times",
    },
    "hedge_tokens": {
        "and", "oh", "also", "plus", "in", "from", "by", "with", "or", "but",
        "not", "except", "unless", "if", "make", "sure", "actually", "sorry",
        "wait", "oops", "rather", "instead", "nahi", "nahin", "nhi", "matlab", "no",
    },
    "stopwords": {
        "about", "after", "again", "around", "before", "being", "between",
        "brother", "chahiye", "could", "daily", "doing", "during", "every",
        "family", "fancy", "flashy", "friend", "getting", "gift", "going",
        "have", "having", "hello", "hindi", "items", "looking", "maybe",
        "money", "month", "mother", "mujhe", "needed", "needs", "never",
        "nothing", "office", "order", "other", "pair", "party", "person",
        "please", "price", "quality", "quick", "range", "really", "require",
        "required", "requiring", "search", "should", "shown", "showing",
        "simple", "sister", "some", "something", "someone", "special",
        "style", "stylish", "summer", "thank", "thanks", "there", "these",
        "thing", "things", "think", "those", "today", "tomorrow", "travel",
        "under", "wanted", "wants", "wearing", "wedding", "where", "which",
        "while", "winter", "without", "woman", "women", "would", "yours",
    },
}


def _build_phrase_tables():
    """Compile normalized phrase maps from lexicon.py (longest phrases first)."""
    # Map phrase -> (slot, canonical_value, confidence, priority)
    slot_phrases: Dict[str, Tuple[str, str, float]] = {}

    def add_map(mapping: Dict[str, str], slot: str, conf: float) -> None:
        for surface, canon in mapping.items():
            key = " ".join(surface.lower().split())
            if key not in slot_phrases or conf > slot_phrases[key][2]:
                slot_phrases[key] = (slot, canon, conf)

    add_map(lexicon.CATEGORY_SYNONYMS, "category", CONFIG["conf_synonym"])
    add_map(lexicon.CATEGORY_EXACT, "category", CONFIG["conf_exact"])
    add_map(lexicon.COLOUR_SYNONYMS, "colour", CONFIG["conf_synonym"])
    add_map(lexicon.COLOUR_EXACT, "colour", CONFIG["conf_exact"])
    add_map(lexicon.BRAND_EXACT, "brand", CONFIG["conf_exact"])
    add_map(lexicon.SIZE_SYNONYMS, "size", CONFIG["conf_synonym"])
    add_map(lexicon.SIZE_EXACT, "size", CONFIG["conf_exact"])

    # Numeric size strings ("6".."11", "28".."36") are handled specially so they
    # do not shadow prices or open numbers.
    numeric_sizes: Dict[str, str] = {}
    for k, v in list(lexicon.SIZE_EXACT.items()):
        if k.isdigit():
            numeric_sizes[k] = v
            slot_phrases.pop(k, None)

    cue_phrases: Dict[str, str] = {}
    for m in lexicon.CORRECTION_MARKERS:
        cue_phrases[" ".join(m.lower().split())] = "correction"
    for m in lexicon.LATE_CONSTRAINT_MARKERS:
        key = " ".join(m.lower().split())
        if key not in cue_phrases:
            cue_phrases[key] = "late"
    for m in lexicon.NEGATION_MARKERS:
        key = " ".join(m.lower().split())
        if key not in cue_phrases:
            cue_phrases[key] = "negation"
    for m in lexicon.PRICE_CUES:
        key = " ".join(m.lower().split())
        cue_phrases[key] = "price_pre"
    for m in lexicon.POST_PRICE_CUES:
        key = " ".join(m.lower().split())
        if key not in cue_phrases:
            cue_phrases[key] = "price_post"
    for m in lexicon.SIZE_CUE_WORDS:
        key = " ".join(m.lower().split())
        cue_phrases[key] = "size_cue"

    # Non-fuzzy blocklist: all cues, numbers, multipliers, modifiers, stopwords
    non_fuzzy: Set[str] = set(CONFIG["stopwords"])
    for phrase in cue_phrases:
        non_fuzzy.update(phrase.split())
    for d in (
        lexicon.ENGLISH_NUMBERS,
        lexicon.ENGLISH_MULTIPLIERS,
        lexicon.HINDI_NUMBERS,
        lexicon.HINDI_FRACTIONS,
        lexicon.HINDI_PREFIX_MODIFIERS,
        lexicon.HINDI_MULTIPLIERS,
    ):
        non_fuzzy.update(d.keys())

    # Fuzzy candidate vocab (only single-word keys for category, colour, brand)
    fuzzy_vocab: List[Tuple[str, str, str]] = []
    for surface, (slot, canon, _conf) in slot_phrases.items():
        if slot in ("category", "colour", "brand") and " " not in surface and len(surface) >= 4:
            fuzzy_vocab.append((surface, slot, canon))

    return slot_phrases, numeric_sizes, cue_phrases, non_fuzzy, fuzzy_vocab


_SLOT_PHRASES, _NUMERIC_SIZES, _CUE_PHRASES, _NON_FUZZY, _FUZZY_VOCAB = _build_phrase_tables()

_ALL_NUM_WORDS: Dict[str, float] = {}
_ALL_NUM_WORDS.update(lexicon.ENGLISH_NUMBERS)
_ALL_NUM_WORDS.update(lexicon.HINDI_NUMBERS)

_ALL_MULTIPLIERS: Dict[str, int] = {}
_ALL_MULTIPLIERS.update(lexicon.ENGLISH_MULTIPLIERS)
_ALL_MULTIPLIERS.update(lexicon.HINDI_MULTIPLIERS)

_POST_CUES_SET: Set[str] = {" ".join(m.lower().split()) for m in lexicon.POST_PRICE_CUES}
_PRE_CUES_SET: Set[str] = {" ".join(m.lower().split()) for m in lexicon.PRICE_CUES}
_CORR_SET: Set[str] = {" ".join(m.lower().split()) for m in lexicon.CORRECTION_MARKERS}
_NEG_SET: Set[str] = {" ".join(m.lower().split()) for m in lexicon.NEGATION_MARKERS}
_SIZE_CUE_SET: Set[str] = {" ".join(m.lower().split()) for m in lexicon.SIZE_CUE_WORDS}

_DIGIT_K_RE = re.compile(r"^(\d+(?:\.\d+)?)k$")
_DIGIT_RE = re.compile(r"^\d+(?:\.\d+)?$")
_NUM_PART_SET: Set[str] = set(_ALL_NUM_WORDS) | set(_ALL_MULTIPLIERS)

_FUZZY_BY_LEN: Dict[int, List[Tuple[str, str, str, FrozenSet[str]]]] = {}
for _surf, _slot, _canon in _FUZZY_VOCAB:
    _FUZZY_BY_LEN.setdefault(len(_surf), []).append((_surf, _slot, _canon, frozenset(_surf)))


def _normalize_raw_word(raw_word: str) -> Tuple[List[str], bool]:
    """Normalize one streaming input word into sub-tokens and trailing-punct flag."""
    text = raw_word.strip()
    if not text:
        return [], False

    has_end_punct = text[-1] in ",.;:!?"
    # Strip surrounding punctuation while preserving currency symbol
    cleaned = text.strip(" \t\r\n\"'()[]{}.,;:!?")
    if not cleaned:
        return [], has_end_punct

    low = cleaned.lower()
    # Strip Indian currency suffix like "1500/-"
    if low.endswith("/-"):
        low = low[:-2]
    # Remove thousands commas inside numbers like 1,500
    low = re.sub(r"(?<=\d),(?=\d)", "", low)

    tokens: List[str] = []
    # Split leading currency symbol '₹' or 'rs.' attached to digits
    if low.startswith("₹"):
        tokens.append("₹")
        low = low[1:].strip(".")
    elif low.startswith("rs.") and len(low) > 3 and low[3:].lstrip().replace(",", "").replace(".", "").isdigit():
        tokens.append("rs")
        low = low[3:].strip()
    elif low.startswith("rs") and len(low) > 2 and low[2:].isdigit():
        tokens.append("rs")
        low = low[2:]

    if low:
        # Handle possessive 's on nouns/brands (e.g. "Urbanyx's" -> "urbanyx"),
        # without splitting contractions like "i'm" or "it's".
        if low.endswith("'s") and low not in ("it's", "that's", "what's", "there's", "here's", "let's"):
            low = low[:-2]
        # Strip stray trailing punctuation inside
        low = low.strip(".,;:!?")
        if low:
            # Split hyphenated compound number words like "twenty-five" and optional hyphenated sizes
            if "-" in low and low not in _SLOT_PHRASES and low not in _CUE_PHRASES:
                parts = [p for p in low.split("-") if p]
                if parts and all(
                    p in _NUM_PART_SET or _DIGIT_RE.match(p) or _DIGIT_K_RE.match(p)
                    for p in parts
                ):
                    tokens.extend(parts)
                elif (
                    CONFIG.get("ENABLE_HYPHEN_SIZE_SPLIT")
                    and parts
                    and _SLOT_PHRASES.get(" ".join(parts), (None,))[0] == "size"
                ):
                    tokens.extend(parts)
                else:
                    tokens.append(low)
            else:
                tokens.append(low)

    return tokens, has_end_punct


def _edit_distance(a: str, b: str) -> int:
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _damerau_distance(a: str, b: str) -> int:
    la, lb = len(a), len(b)
    if abs(la - lb) > 2:
        return 3
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i, ca in enumerate(a, 1):
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            best = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                best = min(best, d[i - 2][j - 2] + 1)
            d[i][j] = best
    return d[la][lb]


@lru_cache(maxsize=4096)
def _fuzzy_lookup_cached(
    token: str,
    min_len: int,
    max_len: int,
    min_ratio: float,
    use_damerau: bool = False,
    margin: float = 0.01,
) -> Optional[Tuple[str, str]]:
    if len(token) < min_len or len(token) > max_len or token in _NON_FUZZY:
        return None
    if any(ch.isdigit() for ch in token):
        return None
    tlen = len(token)
    max_dist = 1 if tlen <= 7 else 2
    tchars = frozenset(token)
    best: Optional[Tuple[float, str, str]] = None
    second_diff_score = 0.0
    for cand_len in range(max(4, tlen - max_dist), tlen + max_dist + 1):
        for surface, slot, canon, schars in _FUZZY_BY_LEN.get(cand_len, ()):
            if len(tchars - schars) > max_dist or len(schars - tchars) > max_dist:
                continue
            dist = _damerau_distance(token, surface) if use_damerau else _edit_distance(token, surface)
            if dist > max_dist:
                continue
            if use_damerau:
                ratio = 1.0 - (dist / max(tlen, len(surface)))
            else:
                ratio = SequenceMatcher(None, token, surface).ratio()
            if ratio < min_ratio:
                continue
            if best is None or ratio > best[0]:
                if best is not None and (best[1], best[2]) != (slot, canon):
                    second_diff_score = best[0]
                best = (ratio, slot, canon)
            elif (best[1], best[2]) != (slot, canon) and ratio > second_diff_score:
                second_diff_score = ratio
    if best is None:
        return None
    # Avoid ambiguous ties between different canonical values
    if second_diff_score >= best[0] - margin:
        return None
    return best[1], best[2]


def _fuzzy_lookup(token: str) -> Optional[Tuple[str, str, float]]:
    if CONFIG.get("ENABLE_DAMERAU_FUZZY"):
        hit = _fuzzy_lookup_cached(
            token,
            int(CONFIG["dl_fuzzy_min_len"]),
            int(CONFIG["fuzzy_max_len"]),
            float(CONFIG["dl_min_ratio"]),
            True,
            float(CONFIG["dl_margin"]),
        )
    else:
        hit = _fuzzy_lookup_cached(
            token,
            int(CONFIG["fuzzy_min_len"]),
            int(CONFIG["fuzzy_max_len"]),
            float(CONFIG["fuzzy_min_ratio"]),
            False,
            0.01,
        )
    if hit is None:
        return None
    return hit[0], hit[1], CONFIG["conf_fuzzy"]


class Tracker:
    """Incremental word-by-word slot & discourse state tracker."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.slots: Dict[str, Tuple[Optional[str], float]] = {
            k: (None, 0.0) for k in CONFIG["slot_keys"]
        }
        self.tokens: List[str] = []
        # History of slot assignments: (start_idx, end_idx, slot, prev_value, prev_conf, new_val, new_conf, used_corr)
        self._slot_history: List[Tuple[int, int, str, Optional[str], float, object, float, bool]] = []
        # History of cue triggers: (start_idx, end_idx, kind)
        self._cue_history: List[Tuple[int, int, str]] = []

        self.words_since_change: int = 0
        self.correction_ttl: int = 0
        self.pending_correction: bool = False
        self.price_cue_ttl: int = 0
        self.size_cue_ttl: int = 0
        self.negation_ttl: int = 0

        # Incremental number accumulator state
        self.number_open: bool = False
        self._num_total: float = 0.0
        self._num_current: float = 0.0
        self._num_prefix_mod: float = 0.0
        self._num_has_price_cue: bool = False
        self._num_has_size_cue: bool = False
        self._num_start_idx: Optional[int] = None
        self._num_saw_multiplier: bool = False
        self._last_closed_num: Optional[Tuple[int, int]] = None  # (value, token_idx)
        self._size_candidate: Optional[str] = None
        self._last_size_end_idx: int = -1
        self._last_token_revisable: bool = False

    def _set_slot(
        self,
        slot: str,
        value,
        conf: float,
        start_idx: int,
        end_idx: int,
        force: bool = False,
    ) -> bool:
        old_val, old_conf = self.slots[slot]
        if old_val == value and old_conf >= conf:
            return False
        # Never let a low-confidence fuzzy guess clobber an explicit exact/synonym slot
        # unless a correction marker is active.
        if not force and old_val is not None and not self.pending_correction and conf < CONFIG["conf_synonym"]:
            return False
        used_corr = self.pending_correction
        self._slot_history.append((start_idx, end_idx, slot, old_val, old_conf, value, conf, used_corr))
        self.slots[slot] = (value, conf)
        if self.pending_correction:
            self.pending_correction = False
        if slot == "max_price":
            self.price_cue_ttl = 0
        if slot == "size":
            self._last_size_end_idx = end_idx
            self.size_cue_ttl = 0
        self._last_token_revisable = True
        return True

    def _undo_overlapped_slots(self, start_idx: int, end_idx: int) -> None:
        """Revert any shorter slot matches completely inside [start_idx, end_idx)."""
        while self._slot_history:
            s, e, slot, prev_val, prev_conf, _nv, _nc, used_corr = self._slot_history[-1]
            if s >= start_idx and e <= end_idx:
                self._slot_history.pop()
                self.slots[slot] = (prev_val, prev_conf)
                if used_corr:
                    self.pending_correction = True
            else:
                break

    def _undo_overlapped_cues(self, start_idx: int, end_idx: int) -> None:
        """Revert a spurious cue (e.g. 'no' subsumed by 'no more than')."""
        reverted = False
        while self._cue_history:
            s, e, kind = self._cue_history[-1]
            if s >= start_idx and e <= end_idx:
                self._cue_history.pop()
                if kind == "correction":
                    reverted = True
            else:
                break
        if reverted:
            # Recompute whether an active correction still exists in the window
            has_recent_corr = any(k == "correction" for _, _, k in self._cue_history[-3:])
            if not has_recent_corr:
                self.pending_correction = False
                self.correction_ttl = 0

    def _current_number_value(self) -> int:
        val = self._num_total + self._num_current
        if self._num_prefix_mod != 0.0 and self._num_current == 0.0 and self._num_total == 0.0:
            return 0
        if not math.isfinite(val):
            return 0
        return int(round(val))

    def _reset_number(self) -> None:
        self.number_open = False
        self._num_total = 0.0
        self._num_current = 0.0
        self._num_prefix_mod = 0.0
        self._num_has_price_cue = False
        self._num_has_size_cue = False
        self._num_start_idx = None
        self._num_saw_multiplier = False
        self._size_candidate = None

    def _close_open_number(self, end_idx: int) -> bool:
        """Close any accumulated number, promoting to max_price or size if valid."""
        if not self.number_open and self._num_start_idx is None:
            return False
        changed = False
        val = self._current_number_value()
        start_idx = self._num_start_idx if self._num_start_idx is not None else end_idx

        if val > 0:
            if self._num_has_price_cue and val >= CONFIG["min_plausible_price"]:
                changed = self._set_slot(
                    "max_price",
                    val,
                    CONFIG["conf_exact"],
                    start_idx,
                    end_idx,
                    force=True,
                )
            elif self._num_has_size_cue and str(val) in _NUMERIC_SIZES:
                changed = self._set_slot(
                    "size",
                    _NUMERIC_SIZES[str(val)],
                    CONFIG["conf_exact"],
                    start_idx,
                    end_idx,
                    force=True,
                )
                self.size_cue_ttl = 0
            elif self._size_candidate is not None and not self._num_saw_multiplier:
                changed = self._set_slot(
                    "size",
                    self._size_candidate,
                    CONFIG["conf_size_bare"],
                    start_idx,
                    end_idx,
                    force=self.pending_correction,
                )
            else:
                self._last_closed_num = (val, end_idx)

        self._reset_number()
        return changed

    def _match_longest_phrase(self, table: dict) -> Optional[Tuple[int, int, object]]:
        n = len(self.tokens)
        max_len = min(CONFIG["max_phrase_words"], n)
        for length in range(max_len, 0, -1):
            span = " ".join(self.tokens[n - length : n])
            if span in table:
                return n - length, n, table[span]
        return None

    def _process_token(self, tok: str, has_end_punct: bool) -> bool:
        idx = len(self.tokens)
        self.tokens.append(tok)
        n = len(self.tokens)
        changed = False

        # 1. Check longest-match cue phrases (correction, late, price, size_cue)
        cue_match = self._match_longest_phrase(_CUE_PHRASES)
        if cue_match is not None:
            c_start, c_end, kind = cue_match
            phrase_str = " ".join(self.tokens[c_start:c_end])
            if (
                kind == "negation"
                and not CONFIG.get("ENABLE_EXTENDED_NEGATION")
                and phrase_str in CONFIG["extended_negation_phrases"]
            ):
                cue_match = None
        if cue_match is not None:
            c_start, c_end, kind = cue_match
            span_len = c_end - c_start
            if span_len > 1:
                self._undo_overlapped_cues(c_start, c_end)
                self._undo_overlapped_slots(c_start, c_end)

            self._cue_history.append((c_start, c_end, kind))
            phrase_str = " ".join(self.tokens[c_start:c_end])

            if kind == "correction":
                changed |= self._close_open_number(idx)
                self.pending_correction = True
                self.correction_ttl = CONFIG["correction_window_words"] + 1
                self.negation_ttl = 0
            elif kind == "negation":
                changed |= self._close_open_number(idx)
                self.negation_ttl = 2
            elif kind in ("price_pre", "price_post"):
                promoted_post = False
                if phrase_str in _POST_CUES_SET:
                    if self.number_open or self._num_start_idx is not None:
                        self._num_has_price_cue = True
                        changed |= self._close_open_number(idx)
                        promoted_post = True
                    elif self._last_closed_num is not None:
                        val, num_end = self._last_closed_num
                        if c_start - num_end <= CONFIG["post_cue_max_gap_words"] and val >= CONFIG["min_plausible_price"]:
                            changed |= self._set_slot(
                                "max_price", val, CONFIG["conf_exact"], num_end - 1, c_end, force=True
                            )
                            self._last_closed_num = None
                            promoted_post = True
                if kind == "price_pre" and not promoted_post:
                    changed |= self._close_open_number(idx)
                    self.price_cue_ttl = CONFIG["price_cue_ttl_words"]
            elif kind == "size_cue":
                # e.g. "8 UK" or "32 waist" or "L size"
                self.price_cue_ttl = 0
                if self._size_candidate is not None and not self._num_has_price_cue:
                    changed |= self._set_slot(
                        "size",
                        self._size_candidate,
                        CONFIG["conf_exact"],
                        self._num_start_idx if self._num_start_idx is not None else idx - 1,
                        c_end,
                        force=True,
                    )
                    self._reset_number()
                elif self._last_closed_num is not None:
                    val, num_end = self._last_closed_num
                    if str(val) in _NUMERIC_SIZES and c_start - num_end <= 1:
                        changed |= self._set_slot(
                            "size", _NUMERIC_SIZES[str(val)], CONFIG["conf_exact"], num_end - 1, c_end, force=True
                        )
                        self._last_closed_num = None
                if self._last_size_end_idx == idx:
                    self.size_cue_ttl = 0
                else:
                    self.size_cue_ttl = CONFIG["size_cue_ttl_words"]

            # Notice "₹" or "rs" is a pre-price cue; avoid consuming it as anything else
            if phrase_str in _PRE_CUES_SET or phrase_str in _POST_CUES_SET or phrase_str in _CORR_SET or phrase_str in _SIZE_CUE_SET or phrase_str in _NEG_SET:
                # Special case: "no" is also in CORRECTION_MARKERS, already handled above.
                # Only return early if this phrase isn't also a slot phrase.
                if phrase_str not in _SLOT_PHRASES:
                    if has_end_punct and self.number_open:
                        changed |= self._close_open_number(n)
                    return changed

        # 2. Check longest-match slot phrases (category, colour, brand, letter size)
        slot_match = self._match_longest_phrase(_SLOT_PHRASES)
        if slot_match is not None:
            s_start, s_end, (slot, canon, conf) = slot_match
            # Close any open price number before applying a slot
            if self.number_open or self._num_start_idx is not None:
                changed |= self._close_open_number(s_start)
            if self.negation_ttl > 0:
                self.negation_ttl = 0
                return changed
            if s_end - s_start > 1:
                self._undo_overlapped_slots(s_start, s_end)
                self._undo_overlapped_cues(s_start, s_end)
            changed |= self._set_slot(slot, canon, conf, s_start, s_end)
            if has_end_punct and self.number_open:
                changed |= self._close_open_number(n)
            return changed

        # Non-size distractor followers ("8 year old", "3 pairs") cancel bare numeric size candidates
        if tok in CONFIG["non_size_followers"]:
            if self.number_open or self._num_start_idx is not None:
                self._size_candidate = None
                self._num_has_size_cue = False
                if not self._num_has_price_cue:
                    self._reset_number()
                else:
                    changed |= self._close_open_number(idx)
            self._last_closed_num = None
            return changed

        # 3. Check numeric sizes when explicit size cue is active (and not price cue)
        if tok in _NUMERIC_SIZES and self.size_cue_ttl > 0 and self.price_cue_ttl == 0:
            changed |= self._set_slot(
                "size", _NUMERIC_SIZES[tok], CONFIG["conf_exact"], idx, n, force=True
            )
            self._reset_number()
            self.size_cue_ttl = 0
            return changed

        if tok in _ALL_NUM_WORDS:
            int_val = int(_ALL_NUM_WORDS[tok])
            # Defer tens words ("twenty", "thirty") so "waist thirty four" combines into 34
            is_tens = int_val >= 20 and int_val % 10 == 0
            if not is_tens and self._num_start_idx is None and str(int_val) in _NUMERIC_SIZES and self.size_cue_ttl > 0 and self.price_cue_ttl == 0:
                changed |= self._set_slot(
                    "size", _NUMERIC_SIZES[str(int_val)], CONFIG["conf_exact"], idx, n, force=True
                )
                self._reset_number()
                self.size_cue_ttl = 0
                return changed

        # 4. Incremental number & price parsing
        if self._consume_number_token(tok, idx):
            if has_end_punct and self.number_open:
                # Comma or period after number closes it (e.g. "forty five hundred,", "1,500,")
                # Only close if it's already a complete-looking value or has multiplier/digits>=100
                if self._num_saw_multiplier or self._current_number_value() >= CONFIG["min_plausible_price"]:
                    changed |= self._close_open_number(n)
            elif not self.number_open:
                # Immediately complete number like "1.5k" or digits >= 100
                changed |= self._close_open_number(n)
            return changed

        # Non-number token arrived -> close any open number first
        if self.number_open or self._num_start_idx is not None:
            changed |= self._close_open_number(idx)

        if self.negation_ttl > 0:
            self.negation_ttl = 0
            return changed

        # 5. Last-resort guarded fuzzy match for single token (>=5 chars)
        fuzzy = _fuzzy_lookup(tok)
        if fuzzy is not None:
            slot, canon, conf = fuzzy
            changed |= self._set_slot(slot, canon, conf, idx, n)

        return changed

    def _consume_number_token(self, tok: str, idx: int) -> bool:
        # Case A: "1.5k", "0.8k", "2k"
        m_k = _DIGIT_K_RE.match(tok)
        if m_k:
            if len(m_k.group(1).split(".", 1)[0]) > int(CONFIG["max_number_digits"]):
                return False
            if self._num_start_idx is None:
                self._num_start_idx = idx
                self._num_has_price_cue = self.price_cue_ttl > 0
            self._num_total += float(m_k.group(1)) * 1000.0
            self._num_current = 0.0
            self._num_saw_multiplier = True
            self.number_open = False
            return True

        # Case B: plain digits "1500", "700", "15", "1.5", "8"
        if _DIGIT_RE.match(tok):
            int_part = tok.split(".", 1)[0]
            if len(int_part) > int(CONFIG["max_number_digits"]):
                return False
            val = float(tok)
            if not math.isfinite(val):
                return False
            if self._num_start_idx is None:
                self._num_start_idx = idx
                self._num_has_price_cue = self.price_cue_ttl > 0
                if val.is_integer() and str(int(val)) in _NUMERIC_SIZES and not self._num_has_price_cue:
                    self._size_candidate = _NUMERIC_SIZES[str(int(val))]
            if self._num_prefix_mod != 0.0:
                val = val + self._num_prefix_mod
                self._num_prefix_mod = 0.0
            self._num_current += val
            # Digits >= 100 are complete prices unless a multiplier could follow;
            # small digits (< 100) remain open in case "hundred" / "k" / "sau" follows.
            self.number_open = val < CONFIG["min_plausible_price"]
            return True

        # Case C: Hindi prefix modifiers ("saadhe", "sawa", "paune")
        if tok in lexicon.HINDI_PREFIX_MODIFIERS:
            if self._num_start_idx is None:
                self._num_start_idx = idx
                self._num_has_price_cue = self.price_cue_ttl > 0
            self._num_prefix_mod = lexicon.HINDI_PREFIX_MODIFIERS[tok]
            self.number_open = True
            return True

        # Case D: Hindi standalone fractions ("dedh", "dhai", "aadha")
        if tok in lexicon.HINDI_FRACTIONS:
            if self._num_start_idx is None:
                self._num_start_idx = idx
                self._num_has_price_cue = self.price_cue_ttl > 0
            self._num_current += lexicon.HINDI_FRACTIONS[tok]
            self.number_open = True
            return True

        # Case E: English or Hindi number words ("forty", "five", "teen", "pandrah")
        if tok in _ALL_NUM_WORDS:
            val = float(_ALL_NUM_WORDS[tok])
            if self._num_start_idx is None:
                self._num_start_idx = idx
                self._num_has_price_cue = self.price_cue_ttl > 0
                self._num_has_size_cue = self.size_cue_ttl > 0 and not self._num_has_price_cue
                if val.is_integer() and str(int(val)) in _NUMERIC_SIZES and not self._num_has_price_cue:
                    self._size_candidate = _NUMERIC_SIZES[str(int(val))]
            if self._num_prefix_mod != 0.0:
                val = val + self._num_prefix_mod
                self._num_prefix_mod = 0.0
                self._size_candidate = None
            self._num_current += val
            if (
                not self._num_has_price_cue
                and not self._num_saw_multiplier
                and self._num_current.is_integer()
                and str(int(self._num_current)) in _NUMERIC_SIZES
            ):
                self._size_candidate = _NUMERIC_SIZES[str(int(self._num_current))]
            self.number_open = True
            return True

        # Case F: Multipliers ("hundred", "thousand", "sau", "hazaar", "lakh", "k")
        if tok in _ALL_MULTIPLIERS and (self._num_current > 0 or self._num_total > 0):
            mult = _ALL_MULTIPLIERS[tok]
            base = self._num_current if self._num_current > 0 else 1.0
            self._num_total += base * mult
            self._num_current = 0.0
            self._num_saw_multiplier = True
            self._size_candidate = None
            # After "hundred", "sau", or "k", the number is complete; after
            # "thousand"/"hazaar"/"lakh", a hundreds part ("five hundred") may follow.
            self.number_open = mult >= 1000 and tok != "k"
            return True

        return False

    def update(self, word: str) -> dict:
        """Consume one raw incoming word and return the updated State dict."""
        sub_tokens, has_end_punct = _normalize_raw_word(word)

        if self.correction_ttl > 0:
            self.correction_ttl -= 1
            if self.correction_ttl == 0:
                self.pending_correction = False
        if self.price_cue_ttl > 0:
            self.price_cue_ttl -= 1
        if self.size_cue_ttl > 0:
            self.size_cue_ttl -= 1
        if self.negation_ttl > 0:
            self.negation_ttl -= 1

        self._last_token_revisable = False
        any_change = False
        for i, tok in enumerate(sub_tokens):
            end_punct = has_end_punct and (i == len(sub_tokens) - 1)
            if self._process_token(tok, end_punct):
                any_change = True
            if end_punct:
                self.negation_ttl = 0

        if any_change:
            self.words_since_change = 0
        else:
            self.words_since_change += 1

        return self.state()

    def finalize(self) -> dict:
        """Close any trailing open number or size candidate at end of request."""
        if self.number_open or self._num_start_idx is not None:
            if self._close_open_number(len(self.tokens)):
                self.words_since_change = 0
        return self.state()

    def state(self) -> dict:
        cue_pending = bool(self.price_cue_ttl > 0 or self.size_cue_ttl > 0)
        trailing_hedge = bool(
            self.tokens and (self.tokens[-1] in CONFIG["hedge_tokens"] or self.pending_correction)
        )
        return {
            "slots": dict(self.slots),
            "number_open": self.number_open,
            "recent_correction": self.correction_ttl > 0,
            "words_since_change": self.words_since_change,
            "cue_pending": cue_pending,
            "trailing_hedge": trailing_hedge,
            "last_token_revisable": self._last_token_revisable,
            "tail_tokens": tuple(self.tokens[-4:]),
        }
