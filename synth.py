"""Offline synthetic stress-test request generator.

Generates diverse streaming shopping requests solely from catalogue.csv
and general retail/Hindi templates (never reads dev.jsonl).
"""
import json
import math
from pathlib import Path
import random
from typing import Dict, List, Optional, Tuple

from search import load_catalogue, search

ROOT = Path(__file__).resolve().parent

CONFIG = {
    "seed": 42,
    "num_items": 1800,
    "output_path": ROOT / "data" / "synth.jsonl",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}

OPENERS = [
    "hi I need",
    "looking for",
    "show me",
    "can you find me",
    "do you have",
    "I'm looking for",
    "get me",
    "I want",
]

HINDI_OPENERS = [
    "mujhe chahiye",
    "bhaiya dikhao",
    "mere liye",
    "please dikhana",
]

FILLERS = [
    "for a wedding",
    "for the gym",
    "for office",
    "as a gift",
    "if you have it",
    "nothing too flashy",
    "need it this week",
    "for daily use",
]

TRAILING_HEDGES = [
    "please",
    "thanks",
    "if you have it",
    "if available",
    "for my brother",
    "for office",
]

CORRECTION_MARKERS = [
    "no wait,",
    "sorry,",
    "oops,",
    "actually,",
    "I mean",
    "change that to",
    "rather",
    "wait no,",
]

LATE_MARKERS = [
    "and in",
    "oh, and",
    "also,",
    "make sure it's",
    "one more thing,",
]

CAT_SURFACE = {
    "backpacks": ["backpack", "backpacks", "rucksack", "bag pack"],
    "caps": ["cap", "caps", "baseball cap"],
    "dresses": ["dress", "dresses", "sundress"],
    "headphones": ["headphones", "headset", "earphones"],
    "hoodies": ["hoodie", "hoodies", "hooded sweatshirt", "sweatshirt"],
    "jackets": ["jacket", "jackets", "windbreaker", "bomber jacket"],
    "jeans": ["jeans", "denims", "denim pants"],
    "kurtas": ["kurta", "kurtas", "kurti"],
    "running shoes": ["running shoes", "runners", "jogging shoes", "running sneakers"],
    "sandals": ["sandals", "slides", "floaters", "slippers"],
    "shirts": ["shirt", "shirts", "casual shirt", "formal shirt"],
    "sneakers": ["sneakers", "casual shoes", "casual sneakers"],
    "t-shirts": ["t-shirt", "t shirt", "tshirt", "tee"],
    "track pants": ["track pants", "trackpants", "joggers", "sweatpants"],
    "wallets": ["wallet", "wallets", "card holder"],
    "watches": ["watch", "watches", "wrist watch", "wristwatch"],
}

COLOUR_SURFACE = {
    "beige": ["beige", "cream"],
    "black": ["black", "jet black"],
    "blue": ["blue", "sky blue"],
    "brown": ["brown"],
    "gold": ["gold", "golden"],
    "green": ["green"],
    "grey": ["grey", "gray"],
    "maroon": ["maroon", "burgundy"],
    "navy": ["navy", "navy blue"],
    "olive": ["olive", "olive green"],
    "pink": ["pink", "rose pink"],
    "red": ["red"],
    "silver": ["silver"],
    "tan": ["tan", "khaki"],
    "white": ["white"],
    "yellow": ["yellow", "mustard"],
}

HINDI_COLOURS = {
    "black": "kaala",
    "red": "laal",
    "pink": "gulabi",
    "blue": "neela",
    "green": "hara",
    "white": "safed",
    "yellow": "peela",
    "brown": "bhoora",
}

SIZE_SURFACE = {
    "XS": ["size XS", "XS", "extra small"],
    "S": ["size S", "S", "small"],
    "M": ["size M", "M", "medium"],
    "L": ["size L", "L", "large"],
    "XL": ["size XL", "XL", "extra large"],
    "XXL": ["size XXL", "XXL", "double XL", "2XL"],
}

ENGLISH_ONES = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
    6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
    11: "eleven", 12: "twelve", 15: "fifteen", 20: "twenty",
    25: "twenty five", 30: "thirty", 35: "thirty five", 40: "forty",
    45: "forty five", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty",
}

HINDI_PRE_NUMS = {
    500: "paanch sau",
    700: "saat sau",
    800: "aath sau",
    1000: "ek hazaar",
    1500: "pandrah sau",
    2000: "do hazaar",
    2500: "dhai hazaar",
    3000: "teen hazaar",
    3500: "saadhe teen hazaar",
    4000: "char hazaar",
    4500: "saadhe char hazaar",
    5000: "paanch hazaar",
    6000: "chhe hazaar",
    7500: "saadhe saat hazaar",
}


def format_price_phrase(rng: random.Random, price: int, hindi: bool = False) -> List[str]:
    if hindi and price in HINDI_PRE_NUMS:
        post = rng.choice(["tak", "ke andar", "se kam"])
        return HINDI_PRE_NUMS[price].split() + post.split()

    cue = rng.choice(["under", "below", "within", "max", "up to", "less than", "budget", "not more than"])
    style = rng.choice(["digits", "comma", "k", "rs", "rupee_sym", "words"])
    if style == "k" and price % 100 == 0:
        val = price / 1000.0
        s = f"{int(val)}k" if val.is_integer() else f"{val:.1f}k"
        return cue.split() + [s]
    if style == "comma":
        return cue.split() + [f"{price:,}"]
    if style == "rs":
        return cue.split() + ["Rs.", str(price)]
    if style == "rupee_sym":
        return cue.split() + [f"₹{price}"]
    if style == "words":
        if price % 1000 == 0 and (price // 1000) in ENGLISH_ONES:
            return cue.split() + [ENGLISH_ONES[price // 1000], "thousand"]
        if price % 1000 == 500 and (price // 1000) in ENGLISH_ONES:
            return cue.split() + [ENGLISH_ONES[price // 1000], "thousand", "five", "hundred"]
        if price % 100 == 0 and (price // 100) in ENGLISH_ONES:
            return cue.split() + [ENGLISH_ONES[price // 100], "hundred"]
    return cue.split() + [str(price)]


def format_size_phrase(rng: random.Random, size: str, hindi: bool = False) -> List[str]:
    if size in SIZE_SURFACE:
        return rng.choice(SIZE_SURFACE[size]).split()
    if size in ("28", "30", "32", "34", "36"):
        return rng.choice([[size, "waist"], ["waist", size], ["size", size]])
    # Shoe sizes 6..11
    word_map = {"6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten", "11": "eleven"}
    if hindi and size in {"6": "chhe", "7": "saat", "8": "aath", "9": "nau", "10": "das", "11": "gyarah"}:
        h = {"6": "chhe", "7": "saat", "8": "aath", "9": "nau", "10": "das", "11": "gyarah"}[size]
        if rng.random() < 0.5:
            return [h, "number"]
    choices = [
        ["size", size, "UK"],
        ["UK", size],
        ["size", size],
        ["size", word_map.get(size, size)],
    ]
    return rng.choice(choices)


def maybe_typo(rng: random.Random, word: str) -> str:
    """Introduce one harmless typo on an eligible >=6-char word."""
    clean = word.strip(",.")
    if len(clean) < 6 or not clean.isalpha():
        return word
    idx = rng.randint(1, len(clean) - 2)
    op = rng.choice(["swap", "drop", "dup"])
    if op == "swap" and clean[idx] != clean[idx + 1]:
        mut = clean[:idx] + clean[idx + 1] + clean[idx] + clean[idx + 2 :]
    elif op == "drop":
        mut = clean[:idx] + clean[idx + 1 :]
    else:
        mut = clean[:idx] + clean[idx] + clean[idx:]
    if len(mut) < 5:
        return word
    return mut


def build_unique_filters(rng: random.Random, prod: dict) -> Optional[Tuple[Dict[str, object], int]]:
    """Construct gold filters uniquely matching prod, plus clean max_price if used."""
    base = {
        "category": prod["category"],
        "colour": prod["colour"],
        "size": prod["size"] or None,
        "brand": prod["brand"],
        "max_price": None,
    }
    # Try adding a realistic budget ceiling first
    price = prod["price"]
    budget = int(math.ceil(price / 100.0) * 100)
    if budget == price and rng.random() < 0.4:
        budget += rng.choice([100, 200, 500])

    include_price = rng.random() < 0.7
    if include_price:
        base["max_price"] = budget

    # Optionally drop brand or colour if remaining filters still uniquely match prod
    if rng.random() < 0.25:
        trial = dict(base)
        drop_field = rng.choice(["brand", "colour"])
        trial[drop_field] = None
        hits = search("", trial, k=2)
        if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
            base = trial

    hits = search("", base, k=2)
    if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
        return base, budget

    # Fall back to tight price if needed to disambiguate
    base["max_price"] = price
    hits = search("", base, k=2)
    if len(hits) == 1 and hits[0]["product_id"] == prod["product_id"]:
        return base, price
    return None


def render_slot(rng: random.Random, slot: str, val, hindi: bool = False, typo: bool = False) -> List[str]:
    if slot == "category":
        phrase = rng.choice(CAT_SURFACE[val]).split()
        if typo and len(phrase) == 1:
            phrase[0] = maybe_typo(rng, phrase[0])
        return phrase
    if slot == "colour":
        if hindi and val in HINDI_COLOURS and rng.random() < 0.7:
            return [HINDI_COLOURS[val]]
        phrase = rng.choice(COLOUR_SURFACE[val]).split()
        if typo and len(phrase) == 1 and len(phrase[0]) >= 6:
            phrase[0] = maybe_typo(rng, phrase[0])
        return phrase
    if slot == "brand":
        if typo and " " not in val and len(val) >= 6:
            return [maybe_typo(rng, val)]
        return rng.choice([val.split(), ["from"] + val.split(), ["by"] + val.split(), val.split() + ["brand"]])
    if slot == "size":
        return format_size_phrase(rng, val, hindi=hindi)
    if slot == "max_price":
        return format_price_phrase(rng, val, hindi=hindi)
    return []


def generate_dataset() -> List[dict]:
    rng = random.Random(CONFIG["seed"])
    catalogue = load_catalogue()
    all_brands = sorted({p["brand"] for p in catalogue if p["brand"]})
    all_colours = sorted({p["colour"] for p in catalogue if p["colour"]})

    items: List[dict] = []
    modes = ["plain", "correction", "late_constraint", "code_mixed", "typo"]
    weights = [0.40, 0.24, 0.16, 0.12, 0.08]

    idx = 0
    while len(items) < CONFIG["num_items"]:
        idx += 1
        prod = rng.choice(catalogue)
        built = build_unique_filters(rng, prod)
        if built is None:
            continue
        gold, _budget = built
        mode = rng.choices(modes, weights=weights, k=1)[0]
        hindi = mode == "code_mixed"
        use_typo = mode == "typo"

        active_slots = [k for k in CONFIG["slot_keys"] if gold[k] is not None]
        rng.shuffle(active_slots)

        words: List[str] = []
        tags: List[str] = []

        if hindi:
            tags.append("code_mixed")
            words.extend(rng.choice(HINDI_OPENERS).split())
        else:
            words.extend(rng.choice(OPENERS).split())

        if mode == "late_constraint" and len(active_slots) >= 2:
            tags.append("late_constraint")
            late_slot = active_slots.pop()
            for s in active_slots:
                words.extend(render_slot(rng, s, gold[s], hindi=False))
            words.extend(rng.choice(FILLERS).split())
            if late_slot == "colour":
                words.extend(rng.choice(["and in", "oh, and in"]).split())
            elif late_slot == "brand":
                words.extend(rng.choice(["and from", "oh, and from"]).split())
            else:
                words.extend(rng.choice(LATE_MARKERS).split())
            words.extend(render_slot(rng, late_slot, gold[late_slot], hindi=False))
            if rng.random() < 0.6:
                words.extend(rng.choice(TRAILING_HEDGES).split())

        elif mode == "correction" and len(active_slots) >= 2:
            tags.append("correction")
            corr_slot = rng.choice(active_slots)
            # Choose an alternative initial value for corr_slot
            wrong_val = None
            if corr_slot == "colour":
                wrong_val = rng.choice([c for c in all_colours if c != gold["colour"]])
            elif corr_slot == "brand":
                wrong_val = rng.choice([b for b in all_brands if b != gold["brand"]])
            elif corr_slot == "size":
                if gold["size"] in ("XS", "S", "M", "L", "XL", "XXL"):
                    wrong_val = rng.choice([s for s in ("XS", "S", "M", "L", "XL", "XXL") if s != gold["size"]])
                elif gold["size"] in ("6", "7", "8", "9", "10", "11"):
                    wrong_val = rng.choice([s for s in ("6", "7", "8", "9", "10", "11") if s != gold["size"]])
                else:
                    wrong_val = rng.choice([s for s in ("28", "30", "32", "34", "36") if s != gold["size"]])
            elif corr_slot == "max_price":
                wrong_val = max(400, gold["max_price"] - 500)
                if wrong_val == gold["max_price"]:
                    wrong_val = gold["max_price"] + 500

            if wrong_val is not None:
                # Delayed correction (1-3 words after uniqueness) ~45% of correction cases
                delayed = rng.random() < 0.45
                if delayed:
                    for s in active_slots:
                        val = wrong_val if s == corr_slot else gold[s]
                        words.extend(render_slot(rng, s, val))
                    words.extend(rng.choice(["for the gym", "if you have it", "for office"]).split())
                    words.extend(rng.choice(CORRECTION_MARKERS).split())
                    words.extend(render_slot(rng, corr_slot, gold[corr_slot]))
                else:
                    for s in active_slots:
                        if s == corr_slot:
                            words.extend(render_slot(rng, s, wrong_val))
                            words.extend(rng.choice(CORRECTION_MARKERS).split())
                            words.extend(render_slot(rng, s, gold[s]))
                        else:
                            words.extend(render_slot(rng, s, gold[s]))
            else:
                for s in active_slots:
                    words.extend(render_slot(rng, s, gold[s]))
                tags.remove("correction")
        else:
            if use_typo:
                tags.append("typo")
            typo_done = False
            for s in active_slots:
                do_typo = use_typo and not typo_done and s in ("category", "brand", "colour")
                words.extend(render_slot(rng, s, gold[s], hindi=hindi, typo=do_typo))
                if do_typo:
                    typo_done = True
            if hindi and rng.random() < 0.6:
                words.append("chahiye")
            elif rng.random() < 0.5:
                words.extend(rng.choice(FILLERS).split())

        if rng.random() < 0.35:
            words.extend(rng.choice(TRAILING_HEDGES).split())

        items.append({
            "id": f"synth-{len(items) + 1:04d}",
            "text": " ".join(words),
            "words": words,
            "filters": gold,
            "target": prod["product_id"],
            "tags": tags,
        })

    return items


def main() -> None:
    items = generate_dataset()
    out_path = CONFIG["output_path"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for item in items:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"Generated {len(items)} synthetic requests -> {out_path}")


if __name__ == "__main__":
    main()
