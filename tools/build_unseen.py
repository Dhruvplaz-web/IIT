"""Offline unseen-wording benchmark generator (data/unseen.jsonl).

Reads catalogue.csv ONLY (never dev.jsonl) and verifies every item's gold
filters uniquely identify a single product via search.search.
"""
import json
import math
from pathlib import Path
import random
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from search import load_catalogue, search  # noqa: E402

CONFIG = {
    "seed": 101,
    "num_items": 220,
    "output_path": ROOT / "data" / "unseen.jsonl",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}

CAT_UNSEEN = {
    "backpacks": ["knapsack", "daypack", "rucksack", "laptop bag"],
    "caps": ["baseball cap", "snapback", "sun hat"],
    "dresses": ["sundress", "frock", "midi dress"],
    "headphones": ["earbuds", "earpods", "headset", "wireless earphones"],
    "hoodies": ["sweater", "pullover", "hooded sweatshirt"],
    "jackets": ["windcheater", "bomber", "windbreaker", "parka"],
    "jeans": ["denims", "denim pants", "slim jeans"],
    "kurtas": ["kurti", "tunic", "kurta"],
    "running shoes": ["trainers", "jogging shoes", "athletic shoes"],
    "sandals": ["flip flops", "chappals", "slides", "floaters"],
    "shirts": ["collared shirt", "button-down", "linen shirt"],
    "sneakers": ["kicks", "sneakers", "canvas shoes"],
    "t-shirts": ["tee", "half-sleeve tee", "round neck tshirt"],
    "track pants": ["lowers", "gym pants", "joggers", "sweatpants"],
    "wallets": ["bifold", "card holder", "leather wallet"],
    "watches": ["wrist watch", "timepiece", "analog watch"],
}

COLOUR_UNSEEN = {
    "beige": ["beige", "cream", "off white"],
    "black": ["jet black", "black", "kala"],
    "blue": ["sky blue", "blue", "neela"],
    "brown": ["brown", "bhoora"],
    "gold": ["gold", "golden"],
    "green": ["green", "hara"],
    "grey": ["charcoal", "grey", "gray"],
    "maroon": ["maroon", "burgundy"],
    "navy": ["navy", "dark blue", "navy blue"],
    "olive": ["olive", "army green", "olive green"],
    "pink": ["pink", "gulabi"],
    "red": ["red", "crimson", "laal"],
    "silver": ["silver"],
    "tan": ["tan", "khaki"],
    "white": ["white", "ivory", "safed"],
    "yellow": ["yellow", "mustard", "peela"],
}

ENGLISH_TENS_UNITS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
    15: "fifteen", 20: "twenty", 25: "twenty-five", 30: "thirty",
    32: "thirty two", 34: "thirty four", 35: "thirty-five",
    36: "thirty six", 28: "twenty eight", 40: "forty", 45: "forty-five",
    50: "fifty", 60: "sixty", 75: "seventy-five",
}

HINDI_PRICES = {
    500: "paanch sau",
    1000: "ek hazaar",
    1500: "dedh hazaar",
    2000: "do hazaar",
    2500: "dhai hazaar",
    3000: "teen hazaar",
    3500: "saadhe teen hazaar",
}


def format_unseen_price(rng: random.Random, price: int, hindi: bool = False) -> List[str]:
    if hindi and price in HINDI_PRICES:
        post = rng.choice(["tak", "ke andar", "se kam"])
        return HINDI_PRICES[price].split() + post.split()

    style = rng.choice([
        "two_k", "rs_slash", "rupees_post", "hyphen_hundred",
        "rupee_k", "around_max", "ceiling_of", "not_more_than", "plain_k",
    ])
    if style == "two_k" and price % 1000 == 0 and (price // 1000) in ENGLISH_TENS_UNITS:
        return [rng.choice(["under", "max", "within"]), ENGLISH_TENS_UNITS[price // 1000], "k"]
    if style == "rs_slash":
        return [rng.choice(["under", "below", "max"]), "rs", f"{price}/-"]
    if style == "rupees_post":
        return [f"{price:,}", "rupees", rng.choice(["max", "budget"])]
    if style == "hyphen_hundred" and price % 100 == 0 and (price // 100) in ENGLISH_TENS_UNITS:
        return [rng.choice(["under", "within", "ceiling of"]), ENGLISH_TENS_UNITS[price // 100], "hundred"]
    if style == "rupee_k" and price % 100 == 0:
        v = price / 1000.0
        s = f"{int(v)}k" if v.is_integer() else f"{v:.1f}k"
        return [rng.choice(["under", "max", "budget"]), f"₹{s}"]
    if style == "around_max":
        return ["around", str(price), "max"]
    if style == "ceiling_of":
        return ["ceiling", "of", f"{price:,}"]
    if style == "not_more_than":
        return ["not", "more", "than", str(price)]
    if price % 100 == 0:
        v = price / 1000.0
        s = f"{int(v)}k" if v.is_integer() else f"{v:.1f}k"
        return [rng.choice(["under", "within"]), s]
    return [rng.choice(["under", "below", "ceiling of"]), str(price)]


def format_unseen_size(rng: random.Random, size: str) -> List[str]:
    word_map = {
        "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten", "11": "eleven",
        "28": "twenty eight", "30": "thirty", "32": "thirty two", "34": "thirty four", "36": "thirty six",
    }
    if size in ("28", "30", "32", "34", "36"):
        return rng.choice([
            ["waist"] + word_map[size].split(),
            word_map[size].split() + ["waist"],
            ["size", size],
        ])
    if size in ("6", "7", "8", "9", "10", "11"):
        w = word_map[size]
        return rng.choice([
            ["size", w, "uk"],
            ["UK", w],
            ["size", size, "UK"],
        ])
    letter_map = {
        "XS": [["extra", "small"], ["size", "XS"]],
        "S": [["small"], ["S", "size"]],
        "M": [["size", "M"], ["medium"]],
        "L": [["large"], ["L", "size"]],
        "XL": [["XL", "size"], ["extra", "large"]],
        "XXL": [["double", "extra", "large"], ["2XL", "size"]],
    }
    return rng.choice(letter_map[size])


def build_unique(rng: random.Random, prod: dict) -> Optional[Dict[str, object]]:
    gold: Dict[str, object] = {
        "category": prod["category"],
        "colour": prod["colour"],
        "size": prod["size"] or None,
        "brand": prod["brand"],
        "max_price": None,
    }
    price = prod["price"]
    budget = int(math.ceil(price / 500.0) * 500)
    if budget < price:
        budget = price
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


def render_unseen_slot(rng: random.Random, slot: str, val, hindi: bool = False) -> List[str]:
    if slot == "category":
        return rng.choice(CAT_UNSEEN[val]).split()
    if slot == "colour":
        cands = COLOUR_UNSEEN[val]
        if not hindi:
            cands = [c for c in cands if c not in ("kala", "neela", "bhoora", "hara", "gulabi", "laal", "safed", "peela")] or cands
        return rng.choice(cands).split()
    if slot == "brand":
        return rng.choice([val.split(), ["from"] + val.split(), ["by"] + val.split()])
    if slot == "size":
        return format_unseen_size(rng, val)
    if slot == "max_price":
        return format_unseen_price(rng, val, hindi=hindi)
    return []


def generate() -> List[dict]:
    rng = random.Random(CONFIG["seed"])
    catalogue = load_catalogue()
    all_colours = sorted({p["colour"] for p in catalogue if p["colour"]})
    all_brands = sorted({p["brand"] for p in catalogue if p["brand"]})

    modes = ["plain", "correction", "late_constraint", "code_mixed", "negation"]
    weights = [0.30, 0.25, 0.20, 0.13, 0.12]
    distractors = [
        "3 pairs",
        "for my 8 year old",
        "in standard quality",
        "please",
        "if you have it",
    ]
    corr_markers = [
        "scratch that", "make that", "no no", "hold on", "instead",
        "change of plan", "or rather", "on second thought", "nahi nahi",
        "I mean", "sorry", "wait",
    ]
    late_markers = [
        "also", "and one more thing,", "preferably in", "by the way,",
        "oh and", "make sure it's",
    ]

    items: List[dict] = []
    while len(items) < CONFIG["num_items"]:
        prod = rng.choice(catalogue)
        gold = build_unique(rng, prod)
        if gold is None:
            continue
        mode = rng.choices(modes, weights=weights, k=1)[0]
        hindi = mode == "code_mixed"
        active = [k for k in CONFIG["slot_keys"] if gold[k] is not None]
        rng.shuffle(active)

        words: List[str] = rng.choice([["I", "want"], ["looking", "for"], ["show", "me"], ["need"]]).copy()
        tags: List[str] = []

        if mode == "negation" and (gold["colour"] or gold["brand"]):
            tags.append("negation")
            neg_slot = "colour" if gold["colour"] and rng.random() < 0.6 else ("brand" if gold["brand"] else "colour")
            wrong_val = rng.choice(
                [c for c in all_colours if c != gold["colour"]]
                if neg_slot == "colour"
                else [b for b in all_brands if b != gold["brand"]]
            )
            post_neg = rng.random() < 0.5
            for s in active:
                if s == neg_slot:
                    if post_neg:
                        words.extend(render_unseen_slot(rng, s, gold[s]))
                        words.extend(rng.choice([["not", wrong_val], ["anything", "but", wrong_val]]))
                    else:
                        words.extend(rng.choice([["not", wrong_val + ","], ["anything", "but", wrong_val + ","]]))
                        words.extend(render_unseen_slot(rng, s, gold[s]))
                else:
                    words.extend(render_unseen_slot(rng, s, gold[s]))
        elif mode == "correction" and len(active) >= 2:
            tags.append("correction")
            corr_slot = rng.choice([s for s in active if s in ("colour", "brand", "size", "max_price")] or active)
            wrong_val = None
            if corr_slot == "colour":
                wrong_val = rng.choice([c for c in all_colours if c != gold["colour"]])
            elif corr_slot == "brand":
                wrong_val = rng.choice([b for b in all_brands if b != gold["brand"]])
            elif corr_slot == "size":
                pool = ("XS", "S", "M", "L", "XL", "XXL") if gold["size"] in ("XS", "S", "M", "L", "XL", "XXL") else (
                    ("6", "7", "8", "9", "10", "11") if gold["size"] in ("6", "7", "8", "9", "10", "11") else ("28", "30", "32", "34", "36")
                )
                wrong_val = rng.choice([s for s in pool if s != gold["size"]])
            elif corr_slot == "max_price":
                wrong_val = max(500, gold["max_price"] - 500)
                if wrong_val == gold["max_price"]:
                    wrong_val = gold["max_price"] + 500

            if wrong_val is not None:
                # Put correction at the very end ~60% of the time
                if rng.random() < 0.6:
                    for s in active:
                        words.extend(render_unseen_slot(rng, s, wrong_val if s == corr_slot else gold[s]))
                    words.extend(rng.choice(corr_markers).split())
                    words.extend(render_unseen_slot(rng, corr_slot, gold[corr_slot]))
                else:
                    for s in active:
                        if s == corr_slot:
                            words.extend(render_unseen_slot(rng, s, wrong_val))
                            words.extend(rng.choice(corr_markers).split())
                            words.extend(render_unseen_slot(rng, s, gold[s]))
                        else:
                            words.extend(render_unseen_slot(rng, s, gold[s]))
            else:
                tags.remove("correction")
                for s in active:
                    words.extend(render_unseen_slot(rng, s, gold[s]))
        elif mode == "late_constraint" and len(active) >= 2:
            tags.append("late_constraint")
            late_slot = active.pop()
            for s in active:
                words.extend(render_unseen_slot(rng, s, gold[s]))
            words.extend(rng.choice(distractors).split())
            if late_slot == "colour":
                words.extend(rng.choice(["preferably in", "by the way, in", "oh and in", "also in"]).split())
            else:
                words.extend(rng.choice(late_markers).split())
            words.extend(render_unseen_slot(rng, late_slot, gold[late_slot]))
        else:
            if hindi:
                tags.append("code_mixed")
            for s in active:
                words.extend(render_unseen_slot(rng, s, gold[s], hindi=hindi))
            if rng.random() < 0.5:
                words.extend(rng.choice(distractors).split())

        items.append({
            "id": f"unseen-{len(items) + 1:04d}",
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
    print(f"Generated {len(items)} unseen-wording requests -> {out}")


if __name__ == "__main__":
    main()
