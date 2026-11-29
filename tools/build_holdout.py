"""Independent held-out evaluation set generator (data/holdout.jsonl).

Uses natural phrasing, novel conversational templates, Hinglish, typos,
negations, and price/size variations distinct from synth.py and build_unseen.py.
Every item is verified against catalogue.csv via search.search for unique target.
"""
import json
import math
from pathlib import Path
import random
import sys
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from search import load_catalogue, search  # noqa: E402

CONFIG = {
    "seed": 777,
    "num_items": 100,
    "output_path": ROOT / "data" / "holdout.jsonl",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}

CAT_PHRASES = {
    "backpacks": ["travel backpack", "rucksack", "college bag", "backpack"],
    "caps": ["baseball cap", "cap", "sun cap"],
    "dresses": ["summer dress", "dress", "frock"],
    "headphones": ["wireless headset", "headphones", "earphones"],
    "hoodies": ["fleece hoodie", "hoodie", "sweatshirt"],
    "jackets": ["outerwear jacket", "jacket", "windbreaker"],
    "jeans": ["pair of jeans", "jeans", "denims"],
    "kurtas": ["festive kurta", "kurta", "kurti"],
    "running shoes": ["running shoes", "jogging shoes", "trainers"],
    "sandals": ["casual sandals", "sandals", "floaters", "slides"],
    "shirts": ["casual shirt", "shirt", "oxford shirt"],
    "sneakers": ["everyday sneakers", "sneakers", "canvas shoes"],
    "t-shirts": ["cotton tee", "t-shirt", "tshirt"],
    "track pants": ["track pants", "joggers", "sweatpants"],
    "wallets": ["bifold wallet", "wallet", "card holder"],
    "watches": ["analog watch", "wrist watch", "watch"],
}

HINGLISH_OPEN = [
    "bhai ek",
    "yaar mujhe",
    "please ek",
    "sunno mujhe",
]

NATURAL_OPEN = [
    "hi can you help me pick out",
    "hey I'm shopping for",
    "could you show me",
    "any chance you carry",
    "do u have",
    "I'm hoping to buy",
]


def _typo_word(rng: random.Random, word: str) -> str:
    if len(word) < 5 or not word.isalpha():
        return word
    idx = rng.randint(1, len(word) - 2)
    op = rng.choice(["swap", "drop", "replace"])
    if op == "swap" and word[idx] != word[idx + 1]:
        return word[:idx] + word[idx + 1] + word[idx] + word[idx + 2:]
    if op == "drop":
        return word[:idx] + word[idx + 1:]
    return word[:idx] + rng.choice("aeioust") + word[idx + 1:]


def _format_price(rng: random.Random, price: int, hindi: bool) -> List[str]:
    if hindi:
        return rng.choice([
            [str(price), "ke", "budget", "mein"],
            [str(price), "se", "kam"],
            [str(price), "tak", "chalega"],
        ])
    styles = [
        ["below", "Rs", str(price)],
        ["under", f"Rs.{price}"],
        ["budget", "is", str(price)],
        ["spend", "up", "to", f"{price:,}"],
        ["around", str(price)],
        ["max", f"₹{price}"],
    ]
    if price % 100 == 0:
        v = price / 1000.0
        ks = f"{int(v)}k" if v.is_integer() else f"{v:.1f}k"
        styles.append(["under", ks])
    return rng.choice(styles)


def _format_size(rng: random.Random, size: str) -> List[str]:
    if size in ("XS", "S", "M", "L", "XL", "XXL"):
        words = {
            "XS": ["XS", "extra-small"],
            "S": ["S", "small size"],
            "M": ["M", "medium size"],
            "L": ["L", "large size"],
            "XL": ["XL", "extra-large"],
            "XXL": ["XXL", "double XL"],
        }
        return rng.choice([["size", size], words[size][1].split(), [size]])
    if size in ("28", "30", "32", "34", "36"):
        return rng.choice([["waist", size], [size, "waist"], ["size", size]])
    return rng.choice([["UK", size], [size, "UK"], ["size", size]])


def _unique_gold(rng: random.Random, prod: dict) -> Optional[Dict[str, object]]:
    gold: Dict[str, object] = {
        "category": prod["category"],
        "colour": prod["colour"],
        "size": prod["size"] or None,
        "brand": prod["brand"],
        "max_price": None,
    }
    price = prod["price"]
    budget = int(math.ceil(price / 100.0) * 100)
    if rng.random() < 0.75:
        gold["max_price"] = budget

    if rng.random() < 0.2:
        trial = dict(gold)
        drop = rng.choice(["brand", "colour"])
        trial[drop] = None
        hits = search("", trial, k=2)
        if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
            gold = trial

    hits = search("", gold, k=2)
    if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
        return gold
    gold["max_price"] = price
    hits = search("", gold, k=2)
    if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
        return gold
    return None


def _render_slot(rng: random.Random, slot: str, val, hindi: bool = False, typo: bool = False) -> List[str]:
    if slot == "category":
        phrase = rng.choice(CAT_PHRASES[val]).split()
        if typo and len(phrase) == 1:
            phrase[0] = _typo_word(rng, phrase[0])
        return phrase
    if slot == "colour":
        if typo and len(val) >= 5:
            return [_typo_word(rng, val)]
        return [val]
    if slot == "brand":
        if typo and " " not in val and len(val) >= 5:
            return [_typo_word(rng, val)]
        return rng.choice([val.split(), ["by"] + val.split(), ["from"] + val.split()])
    if slot == "size":
        return _format_size(rng, val)
    if slot == "max_price":
        return _format_price(rng, val, hindi=hindi)
    return []


def generate() -> List[dict]:
    rng = random.Random(CONFIG["seed"])
    catalogue = load_catalogue()
    all_colours = sorted({p["colour"] for p in catalogue if p["colour"]})
    all_brands = sorted({p["brand"] for p in catalogue if p["brand"]})

    modes = ["natural", "hinglish", "typo", "negation", "correction", "late"]
    weights = [0.25, 0.20, 0.15, 0.15, 0.15, 0.10]

    items: List[dict] = []
    while len(items) < CONFIG["num_items"]:
        prod = rng.choice(catalogue)
        gold = _unique_gold(rng, prod)
        if gold is None:
            continue
        mode = rng.choices(modes, weights=weights, k=1)[0]
        hindi = mode == "hinglish"
        active = [k for k in CONFIG["slot_keys"] if gold[k] is not None]
        rng.shuffle(active)

        words: List[str] = (rng.choice(HINGLISH_OPEN) if hindi else rng.choice(NATURAL_OPEN)).split()
        tags: List[str] = []

        if mode == "hinglish":
            tags.append("code_mixed")
            for s in active:
                words.extend(_render_slot(rng, s, gold[s], hindi=True))
            words.extend(rng.choice(["mil jayega kya", "dikha do", "chahiye"]).split())
        elif mode == "typo":
            tags.append("typo")
            did_typo = False
            for s in active:
                do_t = not did_typo and s in ("category", "brand", "colour")
                words.extend(_render_slot(rng, s, gold[s], typo=do_t))
                if do_t:
                    did_typo = True
        elif mode == "negation" and (gold["colour"] or gold["brand"]):
            tags.append("negation")
            neg_slot = "colour" if gold["colour"] and rng.random() < 0.7 else "brand"
            bad = rng.choice([c for c in all_colours if c != gold["colour"]] if neg_slot == "colour" else [b for b in all_brands if b != gold["brand"]])
            for s in active:
                if s == neg_slot:
                    words.extend(_render_slot(rng, s, gold[s]))
                    words.extend(rng.choice([["not", bad], ["skip", bad], ["don't", "want", bad]]))
                else:
                    words.extend(_render_slot(rng, s, gold[s]))
        elif mode == "correction" and len(active) >= 2:
            tags.append("correction")
            cs = rng.choice([s for s in active if s in ("colour", "brand", "size")] or active)
            if cs == "colour":
                wrong = rng.choice([c for c in all_colours if c != gold["colour"]])
            elif cs == "brand":
                wrong = rng.choice([b for b in all_brands if b != gold["brand"]])
            elif cs == "size":
                pool = ("XS", "S", "M", "L", "XL", "XXL") if gold["size"] in ("XS", "S", "M", "L", "XL", "XXL") else (
                    ("6", "7", "8", "9", "10", "11") if gold["size"] in ("6", "7", "8", "9", "10", "11") else ("28", "30", "32", "34", "36")
                )
                wrong = rng.choice([x for x in pool if x != gold["size"]])
            else:
                wrong = None
            for s in active:
                if s == cs and wrong is not None:
                    words.extend(_render_slot(rng, s, wrong))
                    words.extend(rng.choice(["actually wait, make it", "wait sorry,", "oh no,"]).split())
                    words.extend(_render_slot(rng, s, gold[s]))
                else:
                    words.extend(_render_slot(rng, s, gold[s]))
        elif mode == "late" and len(active) >= 2:
            tags.append("late_constraint")
            last = active.pop()
            for s in active:
                words.extend(_render_slot(rng, s, gold[s]))
            words.extend(["please", "and", "also"])
            words.extend(_render_slot(rng, last, gold[last]))
        else:
            for s in active:
                words.extend(_render_slot(rng, s, gold[s]))
            words.extend(rng.choice(["please", "for weekend wear", "thanks"]).split())

        items.append({
            "id": f"holdout-{len(items) + 1:04d}",
            "text": " ".join(words),
            "words": words,
            "filters": gold,
            "target": prod["product_id"],
            "tags": tags,
        })
    return items


def main() -> None:
    items = generate()
    out = CONFIG["output_path"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"Generated {len(items)} holdout requests -> {out}")


if __name__ == "__main__":
    main()
