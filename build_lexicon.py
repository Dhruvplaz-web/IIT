"""Offline lexicon generator.

Reads catalogue.csv to extract canonical category, colour, brand, and size
vocabularies (with singular/plural forms), combines them with general retail
and Hindi-English synonym tables, number words, and discourse markers, and
writes lexicon.py.

Usage:
    python build_lexicon.py
"""
import csv
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent

CONFIG = {
    "catalogue_path": ROOT / "catalogue.csv",
    "output_path": ROOT / "lexicon.py",
}

# Hand-written general retail category synonyms -> canonical catalogue category
CATEGORY_SYNONYMS: Dict[str, str] = {
    # backpacks
    "backpack": "backpacks",
    "bag pack": "backpacks",
    "bag packs": "backpacks",
    "bagpack": "backpacks",
    "bagpacks": "backpacks",
    "rucksack": "backpacks",
    "rucksacks": "backpacks",
    "daypack": "backpacks",
    "daypacks": "backpacks",
    "school bag": "backpacks",
    "school bags": "backpacks",
    "laptop bag": "backpacks",
    "laptop bags": "backpacks",
    "knapsack": "backpacks",
    "knapsacks": "backpacks",
    # caps
    "cap": "caps",
    "baseball cap": "caps",
    "baseball caps": "caps",
    "hat": "caps",
    "hats": "caps",
    "snapback": "caps",
    "snapbacks": "caps",
    "beanie": "caps",
    "beanies": "caps",
    "sun hat": "caps",
    "topi": "caps",
    # dresses
    "dress": "dresses",
    "sundress": "dresses",
    "sundresses": "dresses",
    "midi dress": "dresses",
    "maxi dress": "dresses",
    "summer dress": "dresses",
    "shift dress": "dresses",
    "frock": "dresses",
    "frocks": "dresses",
    "one piece": "dresses",
    "one-piece": "dresses",
    "gown": "dresses",
    "gowns": "dresses",
    # headphones
    "headphone": "headphones",
    "headset": "headphones",
    "headsets": "headphones",
    "earphone": "headphones",
    "earphones": "headphones",
    "earbud": "headphones",
    "earbuds": "headphones",
    "earpods": "headphones",
    "neckband": "headphones",
    "bluetooth headphones": "headphones",
    "wireless headphones": "headphones",
    "over ear headphones": "headphones",
    # hoodies
    "hoodie": "hoodies",
    "hoody": "hoodies",
    "hooded sweatshirt": "hoodies",
    "hooded sweatshirts": "hoodies",
    "hooded pullover": "hoodies",
    "sweatshirt": "hoodies",
    "sweatshirts": "hoodies",
    "sweater": "hoodies",
    "sweaters": "hoodies",
    "pullover": "hoodies",
    "pullovers": "hoodies",
    "zip hoodie": "hoodies",
    "fleece hoodie": "hoodies",
    # jackets
    "jacket": "jackets",
    "windcheater": "jackets",
    "windcheaters": "jackets",
    "windbreaker": "jackets",
    "windbreakers": "jackets",
    "bomber": "jackets",
    "bomber jacket": "jackets",
    "bomber jackets": "jackets",
    "puffer": "jackets",
    "puffer jacket": "jackets",
    "denim jacket": "jackets",
    "coat": "jackets",
    "coats": "jackets",
    "blazer": "jackets",
    "blazers": "jackets",
    "parka": "jackets",
    "parkas": "jackets",
    # jeans
    "jean": "jeans",
    "denim": "jeans",
    "denims": "jeans",
    "denim pants": "jeans",
    "blue jeans": "jeans",
    "slim jeans": "jeans",
    "skinny jeans": "jeans",
    "straight jeans": "jeans",
    "tapered jeans": "jeans",
    # kurtas
    "kurta": "kurtas",
    "kurti": "kurtas",
    "kurtis": "kurtas",
    "kurta pajama": "kurtas",
    "kurta pyjama": "kurtas",
    "tunic": "kurtas",
    "tunics": "kurtas",
    # running shoes
    "running shoe": "running shoes",
    "runner": "running shoes",
    "runners": "running shoes",
    "jogging shoe": "running shoes",
    "jogging shoes": "running shoes",
    "running sneaker": "running shoes",
    "running sneakers": "running shoes",
    "trainer": "running shoes",
    "trainers": "running shoes",
    "sports shoe": "running shoes",
    "sports shoes": "running shoes",
    "sport shoes": "running shoes",
    "athletic shoes": "running shoes",
    "marathon shoes": "running shoes",
    # sandals
    "sandal": "sandals",
    "slide": "sandals",
    "slides": "sandals",
    "floater": "sandals",
    "floaters": "sandals",
    "flip flop": "sandals",
    "flip flops": "sandals",
    "flip-flop": "sandals",
    "flip-flops": "sandals",
    "slipper": "sandals",
    "slippers": "sandals",
    "chappal": "sandals",
    "chappals": "sandals",
    "pool slides": "sandals",
    # shirts
    "shirt": "shirts",
    "button down": "shirts",
    "button-down": "shirts",
    "button up": "shirts",
    "button-up": "shirts",
    "formal shirt": "shirts",
    "formal shirts": "shirts",
    "casual shirt": "shirts",
    "casual shirts": "shirts",
    "dress shirt": "shirts",
    "dress shirts": "shirts",
    "collared shirt": "shirts",
    "oxford shirt": "shirts",
    "linen shirt": "shirts",
    "kameez": "shirts",
    # sneakers
    "sneaker": "sneakers",
    "casual shoe": "sneakers",
    "casual shoes": "sneakers",
    "casual sneaker": "sneakers",
    "casual sneakers": "sneakers",
    "kicks": "sneakers",
    "canvas shoes": "sneakers",
    "skate shoes": "sneakers",
    "walking shoes": "sneakers",
    "lifestyle shoes": "sneakers",
    "plimsolls": "sneakers",
    "low top": "sneakers",
    "low tops": "sneakers",
    # t-shirts
    "t-shirt": "t-shirts",
    "t shirt": "t-shirts",
    "t shirts": "t-shirts",
    "tshirt": "t-shirts",
    "tshirts": "t-shirts",
    "tee": "t-shirts",
    "tees": "t-shirts",
    "tee shirt": "t-shirts",
    "tee shirts": "t-shirts",
    "crew neck": "t-shirts",
    "crewneck": "t-shirts",
    "round neck": "t-shirts",
    "polo tee": "t-shirts",
    "graphic tee": "t-shirts",
    "half-sleeve tee": "t-shirts",
    "half sleeve tee": "t-shirts",
    # track pants
    "track pant": "track pants",
    "trackpant": "track pants",
    "trackpants": "track pants",
    "track-pant": "track pants",
    "track-pants": "track pants",
    "jogger": "track pants",
    "joggers": "track pants",
    "sweatpant": "track pants",
    "sweatpants": "track pants",
    "sweat pant": "track pants",
    "sweat pants": "track pants",
    "gym pants": "track pants",
    "lounge pants": "track pants",
    "running pants": "track pants",
    "track trousers": "track pants",
    "lower": "track pants",
    "lowers": "track pants",
    "pyjama": "track pants",
    "pajama": "track pants",
    # wallets
    "wallet": "wallets",
    "bifold": "wallets",
    "bi-fold": "wallets",
    "trifold": "wallets",
    "card holder": "wallets",
    "cardholder": "wallets",
    "billfold": "wallets",
    "purse": "wallets",
    "batua": "wallets",
    # watches
    "watch": "watches",
    "wristwatch": "watches",
    "wristwatches": "watches",
    "wrist watch": "watches",
    "wrist watches": "watches",
    "timepiece": "watches",
    "timepieces": "watches",
    "smartwatch": "watches",
    "analog watch": "watches",
    "digital watch": "watches",
    "chronograph": "watches",
    "ghadi": "watches",
}

# Multiword colours and English/Hindi colour synonyms -> canonical colour
COLOUR_SYNONYMS: Dict[str, str] = {
    # multiword English colours
    "navy blue": "navy",
    "dark blue": "navy",
    "midnight blue": "navy",
    "olive green": "olive",
    "army green": "olive",
    "military green": "olive",
    "light brown": "tan",
    "camel brown": "tan",
    "sandy brown": "tan",
    "off white": "beige",
    "off-white": "beige",
    "cream beige": "beige",
    "wine red": "maroon",
    "burgundy red": "maroon",
    "dark red": "maroon",
    "charcoal grey": "grey",
    "charcoal gray": "grey",
    "ash grey": "grey",
    "ash gray": "grey",
    "slate grey": "grey",
    "slate gray": "grey",
    "sky blue": "blue",
    "royal blue": "blue",
    "cobalt blue": "blue",
    "jet black": "black",
    "snow white": "white",
    "mustard yellow": "yellow",
    "forest green": "green",
    "emerald green": "green",
    "baby pink": "pink",
    "rose pink": "pink",
    # single-word English variants
    "gray": "grey",
    "golden": "gold",
    "silvery": "silver",
    "burgundy": "maroon",
    "wine": "maroon",
    "crimson": "red",
    "scarlet": "red",
    "cream": "beige",
    "ivory": "white",
    "khaki": "tan",
    "camel": "tan",
    "charcoal": "grey",
    "mustard": "yellow",
    "amber": "yellow",
    "magenta": "pink",
    "indigo": "navy",
    # Hindi colours (romanised)
    "kaala": "black",
    "kala": "black",
    "kaali": "black",
    "kali": "black",
    "kaale": "black",
    "kale": "black",
    "laal": "red",
    "lal": "red",
    "gulabi": "pink",
    "gulaabi": "pink",
    "neela": "blue",
    "nila": "blue",
    "neeli": "blue",
    "nili": "blue",
    "neele": "blue",
    "gehra neela": "navy",
    "hara": "green",
    "haraa": "green",
    "hari": "green",
    "hare": "green",
    "safed": "white",
    "sfed": "white",
    "ujla": "white",
    "peela": "yellow",
    "pila": "yellow",
    "peeli": "yellow",
    "pili": "yellow",
    "peele": "yellow",
    "bhoora": "brown",
    "bhura": "brown",
    "bhoori": "brown",
    "bhuri": "brown",
    "bhoore": "brown",
    "sunehra": "gold",
    "sunehri": "gold",
    "chandi": "silver",
    "mehendi": "olive",
    "badami": "beige",
    "surmai": "grey",
}

SIZE_WORDS: Dict[str, str] = {
    "extra small": "XS",
    "x small": "XS",
    "x-small": "XS",
    "xs": "XS",
    "small": "S",
    "chhota": "S",
    "chota": "S",
    "medium": "M",
    "med": "M",
    "large": "L",
    "extra large": "XL",
    "x large": "XL",
    "x-large": "XL",
    "xl": "XL",
    "double xl": "XXL",
    "double extra large": "XXL",
    "xx large": "XXL",
    "xx-large": "XXL",
    "2xl": "XXL",
    "2 xl": "XXL",
    "xxl": "XXL",
}

SIZE_CUE_WORDS: List[str] = [
    "size",
    "uk",
    "waist",
    "eu",
    "us",
    "number",
]

ENGLISH_NUMBERS: Dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fourty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

ENGLISH_MULTIPLIERS: Dict[str, int] = {
    "hundred": 100,
    "thousand": 1000,
    "k": 1000,
    "lakh": 100000,
    "lac": 100000,
    "lakhs": 100000,
    "million": 1000000,
}

HINDI_NUMBERS: Dict[str, int] = {
    "ek": 1,
    "ik": 1,
    "do": 2,
    "teen": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "panch": 5,
    "chhe": 6,
    "che": 6,
    "chhah": 6,
    "saat": 7,
    "sat": 7,
    "aath": 8,
    "ath": 8,
    "nau": 9,
    "das": 10,
    "gyarah": 11,
    "gyara": 11,
    "barah": 12,
    "baara": 12,
    "terah": 13,
    "tera": 13,
    "chaudah": 14,
    "chauda": 14,
    "pandrah": 15,
    "pandra": 15,
    "solah": 16,
    "sola": 16,
    "satrah": 17,
    "satra": 17,
    "atharah": 18,
    "athara": 18,
    "unnis": 19,
    "unees": 19,
    "bees": 20,
    "bis": 20,
    "ikkees": 21,
    "baais": 22,
    "teis": 23,
    "chaubis": 24,
    "pachees": 25,
    "pachis": 25,
    "chhabbis": 26,
    "sattais": 27,
    "atthais": 28,
    "untis": 29,
    "tees": 30,
    "tis": 30,
    "ikattis": 31,
    "battis": 32,
    "taintees": 33,
    "chautis": 34,
    "paintees": 35,
    "paintis": 35,
    "chhatis": 36,
    "saintees": 37,
    "adtees": 38,
    "untalis": 39,
    "chalis": 40,
    "chaalis": 40,
    "iktalis": 41,
    "bayalis": 42,
    "taintalis": 43,
    "chawalis": 44,
    "paintalis": 45,
    "paitalis": 45,
    "chhiyalis": 46,
    "saintalis": 47,
    "adtalis": 48,
    "unchas": 49,
    "pachas": 50,
    "pachaas": 50,
    "saath": 60,
    "sattar": 70,
    "assi": 80,
    "nabbe": 90,
}

HINDI_FRACTIONS: Dict[str, float] = {
    "aadha": 0.5,
    "adha": 0.5,
    "dedh": 1.5,
    "dhai": 2.5,
    "dhaai": 2.5,
}

# Prefix modifiers applied to the following number (e.g. "saadhe teen hazaar" -> 3.5 * 1000)
HINDI_PREFIX_MODIFIERS: Dict[str, float] = {
    "saadhe": 0.5,
    "sadhe": 0.5,
    "saade": 0.5,
    "sawa": 0.25,
    "sava": 0.25,
    "paune": -0.25,
}

HINDI_MULTIPLIERS: Dict[str, int] = {
    "sau": 100,
    "hazaar": 1000,
    "hazar": 1000,
    "lakh": 100000,
    "lac": 100000,
}

CORRECTION_MARKERS: List[str] = [
    "no wait",
    "wait no",
    "sorry i meant",
    "i mean",
    "i meant",
    "change that to",
    "change of plan",
    "on second thought",
    "scratch that",
    "hold on",
    "make it",
    "make that",
    "no no",
    "or rather",
    "actually",
    "sorry",
    "oops",
    "rather",
    "wait",
    "instead",
    "nahi nahi",
    "nahi",
    "nahin",
    "nhi",
    "matlab",
    "mera matlab",
    "no",
]

LATE_CONSTRAINT_MARKERS: List[str] = [
    "and make sure",
    "make sure",
    "and one more thing",
    "one more thing",
    "preferably in",
    "preferably",
    "by the way",
    "btw",
    "oh and",
    "and in",
    "and from",
    "and also",
    "also in",
    "also from",
    "and like",
    "also",
    "plus",
]

NEGATION_MARKERS: List[str] = [
    "anything but",
    "other than",
    "except for",
    "excluding",
    "instead of",
    "rather than",
    "without",
    "except",
    "avoid",
    "never",
    "skip",
    "not",
]

# Pre-positional cues before a price (e.g. "under 1500", "Rs. 2000")
PRICE_CUES: List[str] = [
    "not more than",
    "no more than",
    "not exceeding",
    "no higher than",
    "less than",
    "ceiling of",
    "ceiling",
    "cap of",
    "up to",
    "upto",
    "at most",
    "atmost",
    "at max",
    "maximum of",
    "under",
    "below",
    "within",
    "budget",
    "max",
    "maximum",
    "around",
    "rs",
    "rupees",
    "rupee",
    "inr",
]

# Post-positional cues after a price (common in Hindi-English, e.g. "1500 ke andar", "3500 tak")
POST_PRICE_CUES: List[str] = [
    "ke andar",
    "ke niche",
    "ke neeche",
    "se kam",
    "tak",
    "rupees",
    "rupee",
    "rupaye",
    "rs",
    "inr",
    "budget",
    "max",
    "maximum",
]


def singular_plural_forms(term: str) -> Set[str]:
    """Generate simple singular and plural surface variants for a catalogue term."""
    low = term.strip().lower()
    forms: Set[str] = {low}
    if low.endswith("ies") and len(low) > 3:
        forms.add(low[:-3] + "y")
    elif low.endswith("ches") or low.endswith("shes") or low.endswith("sses") or low.endswith("xes"):
        forms.add(low[:-2])
    elif low.endswith("s") and not low.endswith("ss") and len(low) > 2:
        forms.add(low[:-1])
    else:
        if low.endswith("y") and len(low) > 2 and low[-2] not in "aeiou":
            forms.add(low[:-1] + "ies")
        elif low.endswith(("s", "x", "z", "ch", "sh")):
            forms.add(low + "es")
        else:
            forms.add(low + "s")
    return forms


def read_catalogue_vocabs(path: Path) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str], Dict[str, str]]:
    categories: Dict[str, str] = {}
    colours: Dict[str, str] = {}
    brands: Dict[str, str] = {}
    sizes: Dict[str, str] = {}

    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cat = row["category"].strip().lower()
            if cat:
                for form in singular_plural_forms(cat):
                    categories[form] = cat

            col = row["colour"].strip().lower()
            if col:
                for form in singular_plural_forms(col):
                    colours[form] = col

            brand = row["brand"].strip()
            if brand:
                brands[brand.lower()] = brand

            size = row["size"].strip()
            if size:
                sizes[size.lower()] = size

    return categories, colours, brands, sizes


def format_dict(name: str, data: dict) -> str:
    items = sorted(data.items(), key=lambda kv: (-len(str(kv[0])), str(kv[0])))
    lines = [f"{name} = {{"]
    for k, v in items:
        lines.append(f"    {k!r}: {v!r},")
    lines.append("}")
    return "\n".join(lines)


def format_list(name: str, items: List[str]) -> str:
    ordered = sorted(set(items), key=lambda s: (-len(s), s))
    lines = [f"{name} = ["]
    for item in ordered:
        lines.append(f"    {item!r},")
    lines.append("]")
    return "\n".join(lines)


def generate_lexicon() -> str:
    cat_exact, col_exact, brand_exact, size_exact = read_catalogue_vocabs(CONFIG["catalogue_path"])

    # Remove any accidental plural collision with synonym overrides
    cat_synonyms = dict(CATEGORY_SYNONYMS)
    for k in list(cat_synonyms.keys()):
        if k in cat_exact and cat_exact[k] == cat_synonyms[k]:
            cat_synonyms.pop(k)

    col_synonyms = dict(COLOUR_SYNONYMS)
    for k in list(col_synonyms.keys()):
        if k in col_exact and col_exact[k] == col_synonyms[k]:
            col_synonyms.pop(k)

    size_synonyms = dict(SIZE_WORDS)
    for k in list(size_synonyms.keys()):
        if k in size_exact and size_exact[k] == size_synonyms[k]:
            size_synonyms.pop(k)

    sections = [
        '"""Auto-generated offline lexicon from catalogue.csv + general retail/Hindi tables.',
        "",
        "Do not edit manually; regenerate via `python build_lexicon.py`.",
        '"""',
        "",
        format_dict("CATEGORY_EXACT", cat_exact),
        "",
        format_dict("CATEGORY_SYNONYMS", cat_synonyms),
        "",
        format_dict("COLOUR_EXACT", col_exact),
        "",
        format_dict("COLOUR_SYNONYMS", col_synonyms),
        "",
        format_dict("BRAND_EXACT", brand_exact),
        "",
        format_dict("SIZE_EXACT", size_exact),
        "",
        format_dict("SIZE_SYNONYMS", size_synonyms),
        "",
        format_list("SIZE_CUE_WORDS", SIZE_CUE_WORDS),
        "",
        format_dict("ENGLISH_NUMBERS", ENGLISH_NUMBERS),
        "",
        format_dict("ENGLISH_MULTIPLIERS", ENGLISH_MULTIPLIERS),
        "",
        format_dict("HINDI_NUMBERS", HINDI_NUMBERS),
        "",
        format_dict("HINDI_FRACTIONS", HINDI_FRACTIONS),
        "",
        format_dict("HINDI_PREFIX_MODIFIERS", HINDI_PREFIX_MODIFIERS),
        "",
        format_dict("HINDI_MULTIPLIERS", HINDI_MULTIPLIERS),
        "",
        format_list("CORRECTION_MARKERS", CORRECTION_MARKERS),
        "",
        format_list("LATE_CONSTRAINT_MARKERS", LATE_CONSTRAINT_MARKERS),
        "",
        format_list("NEGATION_MARKERS", NEGATION_MARKERS),
        "",
        format_list("PRICE_CUES", PRICE_CUES),
        "",
        format_list("POST_PRICE_CUES", POST_PRICE_CUES),
        "",
    ]
    return "\n".join(sections)


def main() -> None:
    content = generate_lexicon()
    CONFIG["output_path"].write_text(content, encoding="utf-8")
    print(f"Generated {CONFIG['output_path']} ({len(content.splitlines())} lines)")


if __name__ == "__main__":
    main()
