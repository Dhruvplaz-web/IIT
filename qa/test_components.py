"""Seeded property & component test suite (2,000 cases) for Tier 2.1 QA audit.

Read-only QA harness: tests parsing, commit_policy, and Agent without modifying core files.
"""
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
from evaluate import Tools  # noqa: E402
import lexicon  # noqa: E402
import parsing  # noqa: E402


class SeededComponentSuite(unittest.TestCase):
    def test_2000_seeded_cases_properties_and_components(self) -> None:
        rng = random.Random(20261129)
        cats = sorted(lexicon.CATEGORY_EXACT.keys())
        cols = sorted(lexicon.COLOUR_EXACT.keys())
        brands = sorted(lexicon.BRAND_EXACT.keys())
        sizes = ["S", "M", "L", "XL", "8", "9", "32", "XXL"]
        prices = ["500", "1500", "2.5k", "twenty five hundred", "dedh hazaar", "saadhe teen hazaar"]
        corr_cues = ["no wait", "actually", "sorry", "make it"]
        neg_cues = ["not", "no", "except"]
        fillers = ["please", "for", "daily", "wear", "show", "me", "chahiye", "something", "good"]

        agent_a = Agent(Tools())
        agent_b = Agent(Tools())
        tested = 0
        budget = int(commit_policy.CONFIG["MAX_SEARCHES"])

        for idx in range(2000):
            mode = idx % 5
            cat = rng.choice(cats)
            col1, col2 = rng.sample(cols, 2)
            brand = rng.choice(brands)
            size = rng.choice(sizes)
            price = rng.choice(prices)

            if mode == 0:  # plain + number parsing
                words = [rng.choice(fillers), col1, brand] + cat.split() + ["size", size, "under"] + price.split()
            elif mode == 1:  # mid-request correction
                words = [col1, brand] + cat.split() + rng.choice(corr_cues).split() + [col2, "size", size, "below", "2000"]
            elif mode == 2:  # negation
                words = [rng.choice(neg_cues), col1, col2, brand] + cat.split() + ["under", "3000"]
            elif mode == 3:  # fuzzy single-char typo on brand/colour >= 5 chars
                long_cands = [c for c in cols + brands if len(c) >= 6 and " " not in c]
                tok = rng.choice(long_cands)
                pos = rng.randint(1, len(tok) - 2)
                typo = tok[:pos] + tok[pos + 1] + tok[pos] + tok[pos + 2:] if tok[pos] != tok[pos + 1] else tok[:pos] + tok[pos + 1:]
                words = [typo] + cat.split() + ["size", size]
            else:  # random noise + empty/odd tokens
                words = [rng.choice(fillers), "", "...", col1, brand] + cat.split() + [rng.choice(fillers)]

            # Property 1 & 2: observe() never raises & deterministic across fresh vs reused
            agent_a.start(f"qa-{idx}")
            outs_a = []
            for w in words:
                o = agent_a.observe(w)
                self.assertTrue(o is None or isinstance(o, dict))
                outs_a.append(o)
            fin_a = agent_a.finish()
            self.assertLessEqual(agent_a.searches_used, max(budget, 10))
            if fin_a is None:
                # Allowed only if zero products exist everywhere (never true in catalogue)
                self.fail(f"finish() returned None on {words}")

            # Fresh agent must match reused agent_a identically
            fresh = Agent(Tools())
            fresh.start(f"qa-{idx}")
            outs_f = [fresh.observe(w) for w in words]
            fin_f = fresh.finish()
            self.assertEqual(outs_a, outs_f)
            self.assertEqual(fin_a, fin_f)
            self.assertEqual(agent_a.searches_used, fresh.searches_used)

            # Second deterministic run on agent_b with prior dirty request before it
            if idx % 20 == 0:
                agent_b.start("dirty")
                for dw in ["maroon", "Urbanyx", "kurta", "size", "XS", "under", "900"]:
                    agent_b.observe(dw)
                agent_b.finish()
                agent_b.start(f"qa-{idx}")
                outs_b = [agent_b.observe(w) for w in words]
                fin_b = agent_b.finish()
                self.assertEqual(outs_a, outs_b)
                self.assertEqual(fin_a, fin_b)
            tested += 1

        # Component checks: cache reuse & commit gates
        tr = parsing.Tracker()
        for w in ["blue", "Pacevo", "running", "shoes", "size", "9", "if"]:
            st = tr.update(w)
        self.assertTrue(st["trailing_hedge"])
        self.assertEqual(commit_policy.decide(st, 7, 0), "wait")

        a = Agent(Tools())
        a.start("cache-check")
        h1 = a._cached_search("blue", {"colour": "blue"})
        h2 = a._cached_search("blue Pacevo", {"colour": "blue"})
        self.assertEqual(a.searches_used, 1)
        self.assertEqual(h1, h2)
        self.assertEqual(tested, 2000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
