"""Post-v1.0 Improvement Roadmap (Documentation as Code).

This module is documentation only: it is NEVER imported by agent.py,
parsing.py, commit_policy.py, lexicon.py, or evaluate.py.

Priority Table (sorted P0 -> P3; leftover dev loss from Phase 5 = 9.78 pts missed earliness,
0.00 pts wrong finals, 0.00 pts wrong commits, 0.00 pts wasted searches):

| ID     | Priority | Name                                   | Expected Gain (pts)           | Wrong-Commit Risk | Effort (h) | Owner |
|--------|----------|----------------------------------------|-------------------------------|-------------------|------------|-------|
| IMP-01 | P0       | request_length_estimator               | +1.5 to +3.0 (of 9.78 loss)   | low               | 3          | B     |
| IMP-02 | P0       | expected_gain_commit_policy            | +2.0 to +4.5 (of 9.78 loss)   | medium            | 4          | B     |
| IMP-03 | P0       | isotonic_calibration_for_risk_model    | +0.8 to +2.0 (of 9.78 loss)   | low               | 3          | B     |
| IMP-04 | P0       | boosted_stumps_risk_model              | +1.0 to +2.5 (of 9.78 loss)   | low               | 5          | B     |
| IMP-05 | P0       | search_budget_planner                  | +0.5 to +1.5 (of 9.78 loss)   | low               | 3          | B     |
| IMP-06 | P1       | char_ngram_fuzzy_slot_scorer           | +0.3 to +0.8 ESTIMATE (typo)  | low               | 4          | A     |
| IMP-07 | P1       | size_system_disambiguator              | +0.2 to +0.5 ESTIMATE         | none              | 2          | A     |
| IMP-08 | P1       | negation_scope_resolver                | +0.2 to +0.6 ESTIMATE         | low               | 3          | A     |
| IMP-09 | P1       | devanagari_transliteration_normaliser  | +0.5 to +1.5 ESTIMATE (Hindi) | none              | 4          | A     |
| IMP-10 | P1       | asr_homophone_normaliser               | +0.5 to +1.5 ESTIMATE (voice) | low               | 3          | A     |
| IMP-11 | P1       | price_range_and_min_price_support      | +0.1 to +0.4 ESTIMATE         | none              | 2          | A     |
| IMP-12 | P2       | category_from_size_prior               | +0.1 to +0.3 ESTIMATE         | low               | 2          | A     |
| IMP-13 | P2       | tied_candidate_commit_rule             | +0.2 to +0.6 (of 9.78 loss)   | medium            | 3          | B     |
| IMP-14 | P2       | correction_marker_miner                | +0.1 to +0.4 ESTIMATE         | none              | 3          | A     |
| IMP-15 | P2       | lexicon_gap_miner                      | +0.2 to +0.5 ESTIMATE         | none              | 2          | A     |
| IMP-16 | P2       | bootstrap_confidence_interval_for_score| 0.0 (eval rigor)              | none              | 2          | B     |
| IMP-17 | P2       | cost_and_latency_profiler              | 0.0 (observability)           | none              | 2          | B     |
| IMP-18 | P3       | jury_live_mode_input_guard             | 0.0 (hardening)               | none              | 2          | B     |
| IMP-19 | P3       | hidden_set_drift_monitor               | 0.0 (monitoring)              | none              | 3          | B     |
| IMP-20 | P3       | embedding_synonym_fallback             | +0.3 to +0.9 ESTIMATE         | medium            | 6          | A     |
| IMP-21 | P3       | llm_fallback_parse                     | +0.2 to +0.8 ESTIMATE         | medium            | 5          | A     |
"""
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# P0: Unlock Safe Earliness (recovering part of the 9.78 pts missed earliness)
# ---------------------------------------------------------------------------

def request_length_estimator(
    state: Dict[str, Any],
    position: int,
    length_priors: Dict[str, float],
) -> float:
    """[IMP-01 | P0] Estimate remaining words in the current request.

    PURPOSE: Enable the agent to approximate earliness gain g = remaining / total
        at run time without knowing total request length.
    WHERE TO HOOK: build_priors.py (offline length stats) and agent.py
        (Agent._build_decision_state).
    INPUT: Current tracker state dict, 1-based word position, and offline
        conditional mean-length priors keyed by filled slot count.
    OUTPUT: Non-negative float estimate of remaining words until end-of-request.
    ALGORITHM SKETCH: Offline, compute empirical E[N | filled_count, has_price]
        over synth.jsonl (never unseen). At runtime return max(0.0, E[N] - position)
        with a soft floor when trailing_hedge or recent_correction is True.
    EXPECTED GAIN: +1.5 to +3.0 pts (unlocks risk-priced early commits from the
        9.78 pts missed earliness reported by tools/loss_report.py).
    RISK: low (underestimating remaining words reduces earliness; overestimating
        is bounded by expected_gain_commit_policy).
    HOW TO TEST: python tools/eval_unseen.py && python evaluate.py --agent agent.py
        (pass: 0 wrong commits and score > 40.0).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-01 roadmap stub")


def expected_gain_commit_policy(
    state: Dict[str, Any],
    position: int,
    searches_used: int,
    est_remaining_words: float,
    overturn_risk: float,
) -> str:
    """[IMP-02 | P0] Risk-priced commit decision using g / (1 + g) threshold.

    PURPOSE: Replace fixed QUIET_DELAY cutoff with an expected-value gate where
        early commit fires iff expected earliness gain > P_WRONG * overturn_risk.
    WHERE TO HOOK: commit_policy.py (decide).
    INPUT: Decision state, word position, searches_used, estimated remaining words
        (IMP-01), and calibrated overturn probability (IMP-03).
    OUTPUT: Action string in {"wait", "search", "commit"}.
    ALGORITHM SKETCH: Compute g = 0.6 * (est_remaining / (position + est_remaining)).
        Allow commit only if all 7 structural gates pass AND overturn_risk < g / (1.0 + g)
        with a strict safety margin (e.g. risk < 0.005).
    EXPECTED GAIN: +2.0 to +4.5 pts out of the 9.78 pts missed earliness.
    RISK: medium (one miscalibrated commit costs -1.0 plus earliness).
    HOW TO TEST: python tools/sweep.py (pass: 0 wrong commits on tune, val, and unseen,
        and dev SCORE >= 41.0).
    DEPENDS ON: IMP-01, IMP-03.
    """
    raise NotImplementedError("IMP-02 roadmap stub")


def isotonic_calibration_for_risk_model(
    oof_probs: List[float],
    oof_labels: List[int],
) -> List[Tuple[float, float]]:
    """[IMP-03 | P0] Calibrate logistic risk outputs via Pool Adjacent Violators (PAVA).

    PURPOSE: Correct under-confidence/over-confidence in the 0.0-0.2 probability
        tail (see TRAINING.md 10-bin calibration table) where commit thresholds live.
    WHERE TO HOOK: train_risk.py (post-CV fit) and commit_policy.py (score_risk).
    INPUT: Out-of-fold predicted probabilities and binary revision labels.
    OUTPUT: Monotonic piecewise-constant mapping [(bin_upper, calibrated_prob), ...].
    ALGORITHM SKETCH: Pure-Python Pool Adjacent Violators Algorithm (PAVA) over
        sorted OOF pairs, stored in risk_model.json as a compact lookup table.
    EXPECTED GAIN: +0.8 to +2.0 pts out of the 9.78 pts missed earliness by tightening
        tail risk estimates around p < 0.05.
    RISK: low (pure post-processing step; cannot relax structural gates).
    HOW TO TEST: python train_risk.py (pass: Brier score < 0.0951 and monotonic bins).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-03 roadmap stub")


def boosted_stumps_risk_model(
    xs: List[List[float]],
    ys: List[int],
    n_estimators: int = 40,
) -> Dict[str, Any]:
    """[IMP-04 | P0] Pure-Python gradient-boosted decision stumps for prefix risk.

    PURPOSE: Capture non-linear feature interactions (e.g. words_since_change >= 3
        AND trailing_hedge == False AND max_price != None) missed by linear logreg.
    WHERE TO HOOK: train_risk.py and commit_policy.py (score_risk).
    INPUT: Feature matrix xs, binary labels ys, and number of boosting rounds.
    OUTPUT: JSON-serializable ensemble of (feature_idx, threshold, left_val, right_val).
    ALGORITHM SKETCH: Additive logistic loss boosting over depth-1 decision stumps
        evaluated at quantile split points, tuned via 5-fold grouped CV.
    EXPECTED GAIN: +1.0 to +2.5 pts out of the 9.78 pts missed earliness.
    RISK: low (veto-only layer; still bounded by structural gates).
    HOW TO TEST: python train_risk.py (pass: 5-fold CV AUC > 0.9188, Brier < 0.0951).
    DEPENDS ON: IMP-03.
    """
    raise NotImplementedError("IMP-04 roadmap stub")


def search_budget_planner(
    state: Dict[str, Any],
    prior_count: Optional[int],
    searches_remaining: int,
) -> bool:
    """[IMP-05 | P0] Expected-information-gain search scheduler.

    PURPOSE: Avoid spending early search budget on prefixes likely to change within
        1-2 words, reserving searches for high-stability unique states.
    WHERE TO HOOK: agent.py (Agent.observe) and commit_policy.py (decide).
    INPUT: Tracker state, catalogue prior count, and remaining early-search budget.
    OUTPUT: Boolean indicating whether issuing tools.search now has positive EV.
    ALGORITHM SKETCH: Estimate P(unique_now) * E[earliness] vs P(wasted) * 0.02
        using prior_count and risk_model probability before firing tools.search.
    EXPECTED GAIN: +0.5 to +1.5 pts out of the 9.78 pts missed earliness (prevents
        the -0.02 wasted search penalty that rejected Phase 3 risk veto).
    RISK: low (conservative scheduling only reduces unnecessary searches).
    HOW TO TEST: python tools/budget_sweep.py (pass: searches <= 1.05 at budget=2).
    DEPENDS ON: IMP-03, IMP-04.
    """
    raise NotImplementedError("IMP-05 roadmap stub")


# ---------------------------------------------------------------------------
# P1: Language Robustness & Generalisation
# ---------------------------------------------------------------------------

def char_ngram_fuzzy_slot_scorer(
    token: str,
    vocab: List[Tuple[str, str, str]],
    ngram_range: Tuple[int, int] = (3, 4),
) -> Optional[Tuple[str, str, float]]:
    """[IMP-06 | P1] Character n-gram TF-IDF cosine scorer for unknown/typo tokens.

    PURPOSE: Recover multi-character typos and unseen morphological variants that
        SequenceMatcher ratio >= 0.84 misses (7.2% of synth typo tag).
    WHERE TO HOOK: parsing.py (_fuzzy_lookup).
    INPUT: Normalized token, list of (surface, slot, canon) tuples, n-gram bounds.
    OUTPUT: Optional (slot, canonical_value, confidence) if margin > threshold.
    ALGORITHM SKETCH: Precompute char 3-4 gram IDF vectors at module import; score
        cosine similarity and accept only if best - second_best_diff_canon >= 0.12.
    EXPECTED GAIN: +0.3 to +0.8 pts ESTIMATE (recovers remaining 10/138 synth typos).
    RISK: low (guarded by non-fuzzy blocklist, min_len >= 5, and margin check).
    HOW TO TEST: python tools/stress.py && python tools/eval_unseen.py (pass: typo >= 0.96,
        dev & unseen accuracy == 1.000).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-06 roadmap stub")


def size_system_disambiguator(
    raw_token: str,
    current_category: Optional[str],
    size_cue_active: bool,
) -> Optional[str]:
    """[IMP-07 | P1] Disambiguate alpha, UK shoe, and waist size systems by category.

    PURPOSE: Prevent bare numbers (e.g. 8 vs 32) from attaching to categories that
        use a different sizing system or have no sizes (watches, wallets, caps).
    WHERE TO HOOK: parsing.py (Tracker._process_token / _close_open_number).
    INPUT: Normalized token, currently predicted category (or None), and cue flag.
    OUTPUT: Canonical size string if compatible with category, else None.
    ALGORITHM SKETCH: Offline table mapping each category to allowed size family
        {alpha, uk_shoe, waist, none}; reject incompatible bare-number promotions.
    EXPECTED GAIN: +0.2 to +0.5 pts ESTIMATE on unseen distractor-heavy inputs.
    RISK: none (blocks invalid bare-number size false positives).
    HOW TO TEST: python tools/eval_unseen.py && python tests/test_robustness.py
        (pass: 0 regressions, unseen 1.000).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-07 roadmap stub")


def negation_scope_resolver(
    tokens: List[str],
    neg_idx: int,
    window: int = 3,
) -> Tuple[int, int]:
    """[IMP-08 | P1] Clause-aware negation scope beyond fixed 2-token TTL.

    PURPOSE: Handle longer negated spans ("anything except bright navy blue") and
        paired exclusions ("neither Pacevo nor Strydo") cleanly.
    WHERE TO HOOK: parsing.py (Tracker._process_token).
    INPUT: Token stream, index of detected negation marker, max scope window.
    OUTPUT: Token span [start_idx, end_idx) suppressed from slot assignment.
    ALGORITHM SKETCH: Extend negation scope across adjectives/conjunctions ("nor",
        "or") until punctuation, a positive replacement cue ("give me", "make it"),
        or window limit is reached.
    EXPECTED GAIN: +0.2 to +0.6 pts ESTIMATE on unseen multi-clause negations.
    RISK: low (over-broad scope could suppress a subsequent positive slot).
    HOW TO TEST: python tools/eval_unseen.py (pass: negation tag accuracy == 1.000).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-08 roadmap stub")


def devanagari_transliteration_normaliser(word: str) -> str:
    """[IMP-09 | P1] Pure-Python rule-based Devanagari-to-Latin transliterator.

    PURPOSE: Map Hindi Devanagari tokens ("काला", "जूते", "हज़ार") to Romanised
        forms understood by lexicon.py so Unicode Hindi works structurally.
    WHERE TO HOOK: parsing.py (_normalize_raw_word).
    INPUT: Raw incoming word string (possibly mixed Devanagari + ASCII digits).
    OUTPUT: Transliterated lowercase ASCII string with Devanagari digits normalized.
    ALGORITHM SKETCH: Static Unicode codepoint table for Devanagari vowels, matras,
        consonants (with inherent 'a' schwa deletion rule), and numerals ०–९.
    EXPECTED GAIN: +0.5 to +1.5 pts ESTIMATE on Devanagari code-mixed inputs.
    RISK: none (no-op when input contains no U+0900..U+097F characters).
    HOW TO TEST: python tests/test_robustness.py (pass: Devanagari tokens extract slots).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-09 roadmap stub")


def asr_homophone_normaliser(tokens: List[str], idx: int) -> str:
    """[IMP-10 | P1] Context-sensitive ASR homophone repair for voice streaming.

    PURPOSE: Fix speech-to-text homophones such as "size ate" -> "size eight",
        "under to thousand" -> "under two thousand", "for hundred" -> "four hundred".
    WHERE TO HOOK: parsing.py (Tracker._process_token prior to cue/number checks).
    INPUT: Stream token buffer and current token index.
    OUTPUT: Repaired token string (unchanged if context does not trigger).
    ALGORITHM SKETCH: Check 1-token left/right context for size cues or number
        multipliers ("hundred", "thousand", "k", "uk") before mapping {"ate": "eight",
        "to": "two", "too": "two", "for": "four", "won": "one"}.
    EXPECTED GAIN: +0.5 to +1.5 pts ESTIMATE on live Web Speech / ASR voice inputs.
    RISK: low (strictly gated on adjacent number multiplier or size cue).
    HOW TO TEST: python tests/run_cases.py (add ASR homophone cases; pass 100%).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-10 roadmap stub")


def price_range_and_min_price_support(
    tokens: List[str],
    idx: int,
) -> Optional[Tuple[Optional[int], Optional[int]]]:
    """[IMP-11 | P1] Parse min_price and "between X and Y" budget ranges.

    PURPOSE: Support lower-bound and range constraints ("between 1000 and 2500",
        "above 1500", "at least 2k") using search.py's existing min_price filter.
    WHERE TO HOOK: parsing.py (Tracker) and agent.py (Agent.finish).
    INPUT: Token stream and current token index.
    OUTPUT: Optional (min_price, max_price) tuple.
    ALGORITHM SKETCH: Track min_price_cue ("above", "at least", "from", "between")
        separately from max_price_cue; pass min_price only to search.search while
        keeping 5-slot report interface intact.
    EXPECTED GAIN: +0.1 to +0.4 pts ESTIMATE on unseen range queries.
    RISK: none (triggers only on explicit lower-bound cues).
    HOW TO TEST: python tools/eval_unseen.py (pass: 0 regressions, range cases pass).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-11 roadmap stub")


# ---------------------------------------------------------------------------
# P2: Catalogue Priors, Mining & Statistical Rigor
# ---------------------------------------------------------------------------

def category_from_size_prior(
    size_val: str,
    priors: Dict[str, int],
) -> Optional[str]:
    """[IMP-12 | P2] Narrow candidate categories when size system uniquely constrains them.

    PURPOSE: Use waist sizes (28-36 -> jeans) or UK shoe sizes (6-11 -> footwear)
        as soft priors when category has not yet been spoken.
    WHERE TO HOOK: agent.py (Agent._lookup_prior) for early search scheduling.
    INPUT: Extracted canonical size string and offline priors dict.
    OUTPUT: Optional inferred category group hint (never overrides explicit category).
    ALGORITHM SKETCH: If size in {"28","30","32","34","36"} infer jeans-compatible
        prior; never emit into reported filters until category is actually spoken.
    EXPECTED GAIN: +0.1 to +0.3 pts ESTIMATE on early search precision.
    RISK: low (used only for prior estimation, never committed as a slot).
    HOW TO TEST: python tools/sweep.py (pass: 0 wrong commits).
    DEPENDS ON: IMP-07.
    """
    raise NotImplementedError("IMP-12 roadmap stub")


def tied_candidate_commit_rule(
    hits: List[Dict[str, Any]],
    slots: Dict[str, Tuple[Optional[str], float]],
) -> Optional[str]:
    """[IMP-13 | P2] Handle ties when multiple rows share identical shown attributes.

    PURPOSE: Allow safe handling when len(hits) > 1 only because duplicate or
        unfilterable attributes tie, instead of stalling until finish().
    WHERE TO HOOK: commit_policy.py (decide) and agent.py (Agent.observe).
    INPUT: Search hits list (k >= 2) and current tracker slots.
    OUTPUT: Unique product_id if all tie-breaking fields are exhausted and unique, else None.
    ALGORITHM SKETCH: Inspect whether all hits share identical (category, colour, size,
        brand, price); if not, refuse early commit until a discriminating word arrives.
    EXPECTED GAIN: +0.2 to +0.6 pts out of the 9.78 pts missed earliness.
    RISK: medium (committing among non-identical ties risks wrong_commits).
    HOW TO TEST: python evaluate.py --agent agent.py (pass: wrong commits == 0).
    DEPENDS ON: IMP-02.
    """
    raise NotImplementedError("IMP-13 roadmap stub")


def correction_marker_miner(
    jsonl_paths: List[str],
    min_count: int = 2,
) -> List[str]:
    """[IMP-14 | P2] Mine candidate correction markers from synthetic/failure logs.

    PURPOSE: Automatically surface n-grams bridging two differing values of the
        same slot (e.g., "<colour_A> <marker> <colour_B>") for offline lexicon review.
    WHERE TO HOOK: Offline tooling (tools/profile_data.py -> build_lexicon.py).
    INPUT: List of offline JSONL log paths and minimum occurrence threshold.
    OUTPUT: Ranked list of candidate marker phrases not yet in CORRECTION_MARKERS.
    ALGORITHM SKETCH: Scan failure logs where pred_slot != gold_slot and gold_slot
        appeared later; extract intervening 1-3 word spans ranked by frequency.
    EXPECTED GAIN: +0.1 to +0.4 pts ESTIMATE on unseen correction phrasings.
    RISK: none (offline human-reviewed lexicon expansion).
    HOW TO TEST: python tools/profile_data.py (pass: outputs clean candidate list).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-14 roadmap stub")


def lexicon_gap_miner(
    failure_log_path: str,
    catalogue_path: str,
) -> Dict[str, List[str]]:
    """[IMP-15 | P2] Propose missing synonym entries from offline check_filters failures.

    PURPOSE: Automate identifying out-of-vocabulary category/colour tokens in
        offline error logs by correlating OOV tokens with missed gold slot values.
    WHERE TO HOOK: Offline tooling (tools/check_filters.py -> build_lexicon.py).
    INPUT: Path to failure JSONL log and catalogue.csv path.
    OUTPUT: Dict mapping gold slot values to candidate OOV surface terms.
    ALGORITHM SKETCH: Compute PMI between unrecognized request tokens and missed
        gold slot values across failed requests; emit high-PMI candidates.
    EXPECTED GAIN: +0.2 to +0.5 pts ESTIMATE per offline iteration.
    RISK: none (offline curation script only).
    HOW TO TEST: python tools/check_filters.py (pass: 0 crashes on empty failures).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-15 roadmap stub")


def bootstrap_confidence_interval_for_score(
    log_path: str,
    n_resamples: int = 1000,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """[IMP-16 | P2] Compute 95% bootstrap confidence intervals for dev/unseen SCORE.

    PURPOSE: Quantify score variance across 300-request evaluation sets when
        comparing candidate agent configs.
    WHERE TO HOOK: Offline evaluation reporting (tools/loss_report.py).
    INPUT: Path to evaluate.py JSONL log, number of bootstrap resamples, RNG seed.
    OUTPUT: Tuple (mean_score, ci_low_95, ci_high_95) on the 0-100 scale.
    ALGORITHM SKETCH: Sample len(logs) items with replacement using random.Random(seed)
        for n_resamples iterations and return 2.5th / 97.5th percentiles.
    EXPECTED GAIN: 0.0 (evaluation rigor; prevents noise-driven config selection).
    RISK: none.
    HOW TO TEST: python tools/loss_report.py (pass: returns valid CI bounds).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-16 roadmap stub")


def cost_and_latency_profiler(
    agent_spec: str,
    data_path: str,
) -> Dict[str, float]:
    """[IMP-17 | P2] Micro-profile per-stage latency and memory allocations per word.

    PURPOSE: Break down observe() time across normalization, phrase match, number
        parsing, fuzzy lookup, and decision policy to keep p95 << 5 ms/word.
    WHERE TO HOOK: Offline profiling tool under tools/.
    INPUT: Agent spec string and JSONL dataset path.
    OUTPUT: Dict with mean_ms, p95_ms, p99_ms, and per-stage percentage shares.
    ALGORITHM SKETCH: Run cProfile / perf_counter_ns wrappers around Tracker.update
        and commit_policy.decide over dev + synth requests.
    EXPECTED GAIN: 0.0 (observability; protects p95 < 5 ms/word SLA).
    RISK: none.
    HOW TO TEST: python evaluate.py --agent agent.py (pass: p95 < 5.0 ms/word).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-17 roadmap stub")


# ---------------------------------------------------------------------------
# P3: Production Hardening, Drift Monitoring & Optional Semantic Fallbacks
# ---------------------------------------------------------------------------

def jury_live_mode_input_guard(raw_text: str) -> List[str]:
    """[IMP-18 | P3] Sanitize arbitrary live interactive inputs before streaming.

    PURPOSE: Normalize control characters, zero-width spaces, tabs, and extreme
        whitespace bursts from live jury test strings before word splitting.
    WHERE TO HOOK: demo/server.py (simulate_request) and parsing.py.
    INPUT: Raw user input string from UI or live harness.
    OUTPUT: Clean list of bounded-length word tokens ready for Agent.observe.
    ALGORITHM SKETCH: Strip C0/zero-width chars, collapse whitespace, cap per-request
        length cleanly while preserving punctuation cues.
    EXPECTED GAIN: 0.0 (operational hardening for live Round 2 jury demos).
    RISK: none.
    HOW TO TEST: python tests/test_robustness.py (pass: all adversarial inputs safe).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-18 roadmap stub")


def hidden_set_drift_monitor(
    live_logs: List[Dict[str, Any]],
    baseline_profile_path: str,
) -> Dict[str, float]:
    """[IMP-19 | P3] Detect distribution shift in OOV rate, slot fill rate, and latency.

    PURPOSE: Flag when live/hidden requests diverge from catalogue vocabulary or
        dev distributions (e.g., higher fallback relaxation rate or OOV tokens).
    WHERE TO HOOK: Offline telemetry analyzer over results/*.jsonl logs.
    INPUT: List of logged request dicts and path to docs/data_profile.txt baseline.
    OUTPUT: Dict of drift metrics (relaxation_rate, zero_hit_rate, latency_p95).
    ALGORITHM SKETCH: Compare fraction of requests requiring relaxation in finish()
        and min_conf < 0.9 against baseline expectations.
    EXPECTED GAIN: 0.0 (production monitoring; zero runtime impact).
    RISK: none.
    HOW TO TEST: Run on results/dev_log.jsonl and results/unseen_log.jsonl
        (pass: relaxation_rate == 0.0).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-19 roadmap stub")


def embedding_synonym_fallback(
    oov_phrase: str,
    canonical_phrases: List[str],
    threshold: float = 0.78,
) -> Optional[Tuple[str, float]]:
    """[IMP-20 | P3] Offline-precomputed dense/subword synonym expansion fallback.

    PURPOSE: Map unseen retail nouns ("windcheater" -> "jackets") offline or via
        compact quantized word vectors without runtime LLM calls.
    WHERE TO HOOK: build_lexicon.py (offline table enrichment).
    INPUT: Unrecognized phrase, list of canonical category/colour labels, threshold.
    OUTPUT: Optional (canonical_label, cosine_similarity) above threshold.
    ALGORITHM SKETCH: Compute cosine similarity using offline distilled subword
        embeddings during build_lexicon.py; never ship heavy weights at runtime.
    EXPECTED GAIN: +0.3 to +0.9 pts ESTIMATE on unseen domain vocabulary.
    RISK: medium (must review offline candidates to avoid false synonym collisions).
    HOW TO TEST: python tools/eval_unseen.py (pass: 0 regressions, unseen >= 0.95).
    DEPENDS ON: IMP-15.
    """
    raise NotImplementedError("IMP-20 roadmap stub")


def llm_fallback_parse(
    words_so_far: List[str],
    unplaced_tokens: List[str],
    timeout_ms: int = 250,
    enabled: bool = False,
) -> Optional[Dict[str, Any]]:
    """[IMP-21 | P3] Optional, timeout-guarded, call-counted LLM fallback for OOV tokens.

    PURPOSE: Handle rare colloquial paraphrases that no lexicon or fuzzy rule can
        resolve, only when standard parsing leaves key slots empty and enabled=True.
    WHERE TO HOOK: agent.py (Agent.finish only, never in observe(); off by default).
    INPUT: Request word list, unresolved tokens, strict timeout_ms, enabled flag.
    OUTPUT: Optional dict of inferred filter hints with conf <= 0.75, or None.
    ALGORITHM SKETCH: Disabled in stdlib mode (enabled=False). When enabled in an
        external deployment, invoke tiny structured JSON prompt within timeout_ms
        and never allow it to trigger early commit.
    EXPECTED GAIN: +0.2 to +0.8 pts ESTIMATE on extreme long-tail paraphrases.
    RISK: medium (latency, external dependency, hallucinated filters if unchecked).
    HOW TO TEST: python tests/test_robustness.py (pass: off by default, timeout safe).
    DEPENDS ON: None.
    """
    raise NotImplementedError("IMP-21 roadmap stub")
