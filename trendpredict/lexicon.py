"""Controlled vocabulary for trend extraction.

Each canonical term maps to the surface forms that count as a mention. Matching is
longest-first, so "leather jacket" is captured as one item rather than also as "jacket".
"""

from __future__ import annotations

OUTERWEAR, TOP, BOTTOM, ONE_PIECE, FOOTWEAR, BAG, ACCESSORY = (
    "outerwear", "top", "bottom", "one-piece", "footwear", "bag", "accessory",
)

# canonical item -> (slot, aliases)
ITEMS: dict[str, tuple[str, tuple[str, ...]]] = {
    "leather jacket": (OUTERWEAR, ("biker jacket", "moto jacket")),
    "bomber jacket": (OUTERWEAR, ("bomber", "ma-1")),
    "denim jacket": (OUTERWEAR, ("jean jacket", "trucker jacket")),
    "chore coat": (OUTERWEAR, ("chore jacket", "work jacket")),
    "barn jacket": (OUTERWEAR, ("field jacket",)),
    "trench coat": (OUTERWEAR, ("trench", "mac coat")),
    "overcoat": (OUTERWEAR, ("topcoat", "wool coat")),
    "puffer jacket": (OUTERWEAR, ("puffer", "down jacket")),
    "fleece jacket": (OUTERWEAR, ("fleece", "half zip fleece")),
    "shell jacket": (OUTERWEAR, ("rain shell", "hardshell", "anorak")),
    "blazer": (OUTERWEAR, ("sport coat", "suit jacket")),
    "cardigan": (OUTERWEAR, ()),
    "gilet": (OUTERWEAR, ("vest", "puffer vest")),
    "t-shirt": (TOP, ("tee", "t shirt", "tshirt")),
    "graphic tee": (TOP, ("graphic t-shirt", "band tee")),
    "oxford shirt": (TOP, ("ocbd", "button down", "button-down")),
    "flannel shirt": (TOP, ("flannel",)),
    "polo shirt": (TOP, ("polo", "knit polo")),
    "hoodie": (TOP, ("hooded sweatshirt",)),
    "crewneck sweatshirt": (TOP, ("crewneck", "sweatshirt")),
    "knit sweater": (TOP, ("sweater", "jumper", "pullover")),
    "turtleneck": (TOP, ("mock neck", "rollneck")),
    "tank top": (TOP, ("vest top",)),
    "corset top": (TOP, ("corset", "bustier")),
    "baby tee": (TOP, ("shrunken tee",)),
    "jeans": (BOTTOM, ("denim pants",)),
    "baggy jeans": (BOTTOM, ("wide leg jeans", "loose jeans", "barrel jeans")),
    "selvedge denim": (BOTTOM, ("raw denim", "selvage denim")),
    "cargo pants": (BOTTOM, ("cargos", "cargo trousers")),
    "chinos": (BOTTOM, ("khakis",)),
    "pleated trousers": (BOTTOM, ("pleated pants", "trousers", "slacks")),
    "sweatpants": (BOTTOM, ("joggers", "track pants")),
    "shorts": (BOTTOM, ("jorts", "cargo shorts")),
    "midi skirt": (BOTTOM, ("midi", "maxi skirt")),
    "mini skirt": (BOTTOM, ("miniskirt",)),
    "leggings": (BOTTOM, ()),
    "slip dress": (ONE_PIECE, ("satin dress",)),
    "maxi dress": (ONE_PIECE, ()),
    "mini dress": (ONE_PIECE, ()),
    "jumpsuit": (ONE_PIECE, ("boiler suit", "coveralls")),
    "tailored suit": (ONE_PIECE, ("two-piece suit", "double breasted suit", "suit and tie")),
    "sneakers": (FOOTWEAR, ("trainers", "kicks")),
    "chunky sneakers": (FOOTWEAR, ("dad shoes", "dad sneakers")),
    "loafers": (FOOTWEAR, ("penny loafers",)),
    "chelsea boots": (FOOTWEAR, ()),
    "work boots": (FOOTWEAR, ("service boots", "engineer boots")),
    "cowboy boots": (FOOTWEAR, ("western boots",)),
    "derby shoes": (FOOTWEAR, ("derbies", "bluchers")),
    "ballet flats": (FOOTWEAR, ("ballerinas", "mary janes")),
    "clogs": (FOOTWEAR, ("mules",)),
    "sandals": (FOOTWEAR, ("slides",)),
    "trail runners": (FOOTWEAR, ("trail shoes", "hiking shoes")),
    "tote bag": (BAG, ("tote",)),
    "mini bag": (BAG, ("micro bag",)),
    "shoulder bag": (BAG, ("baguette bag",)),
    "crossbody bag": (BAG, ("crossbody", "sling bag")),
    "leather bag": (BAG, ("leather tote",)),
    "backpack": (BAG, ()),
    "beanie": (ACCESSORY, ()),
    "baseball cap": (ACCESSORY, ("cap", "dad hat")),
    "scarf": (ACCESSORY, ("bandana",)),
    "belt": (ACCESSORY, ()),
    "sunglasses": (ACCESSORY, ("shades",)),
    "wristwatch": (ACCESSORY, ("field watch", "dive watch")),
    "silver jewelry": (ACCESSORY, ("silver ring", "silver chain")),
    "gold jewelry": (ACCESSORY, ("gold hoops", "gold chain")),
}

# canonical color -> (hex for display, aliases)
COLORS: dict[str, tuple[str, tuple[str, ...]]] = {
    "black": ("#111111", ("jet black",)),
    "white": ("#f7f7f2", ("off-white", "off white")),
    "cream": ("#efe6d2", ("ecru", "ivory", "oatmeal")),
    "grey": ("#8a8d91", ("gray", "heather grey", "charcoal")),
    "navy": ("#1f2a44", ("navy blue",)),
    "blue": ("#3a6ea5", ("cobalt", "royal blue")),
    "light blue": ("#a9c7e3", ("sky blue", "powder blue", "baby blue")),
    "brown": ("#6b4a2f", ("chocolate", "espresso", "mocha")),
    "tan": ("#c8a27a", ("camel", "khaki", "beige", "sand")),
    "olive": ("#6b6b3a", ("olive green", "army green", "khaki green")),
    "green": ("#2f6b45", ("forest green", "kelly green", "emerald")),
    "sage": ("#a3b18a", ("sage green",)),
    "burgundy": ("#6d1f2f", ("oxblood", "maroon", "wine")),
    "red": ("#b3202a", ("cherry red", "scarlet")),
    "pink": ("#e8a6b8", ("baby pink", "blush", "dusty pink")),
    "purple": ("#5e3a7a", ("plum", "lavender", "lilac")),
    "yellow": ("#e6c440", ("butter yellow", "mustard")),
    "orange": ("#d9692b", ("rust", "burnt orange", "terracotta")),
    "silver": ("#c0c0c0", ("metallic silver",)),
}

MATERIALS: dict[str, tuple[str, ...]] = {
    "leather": ("full grain", "full-grain"),
    "suede": ("nubuck",),
    "denim": ("selvedge", "selvage", "chambray"),
    "wool": ("merino", "tweed", "flannel wool"),
    "cashmere": (),
    "cotton": ("oxford cloth", "jersey", "twill"),
    "linen": (),
    "corduroy": (),
    "nylon": ("ripstop",),
    "gore-tex": ("goretex",),
    "fleece": ("polar fleece", "sherpa"),
    "canvas": ("duck canvas", "waxed canvas"),
    "silk": ("satin",),
    "mohair": (),
    "shearling": (),
    "knit": ("cable knit", "chunky knit"),
    "mesh": (),
}

AESTHETICS: dict[str, tuple[str, ...]] = {
    "quiet luxury": ("old money", "stealth wealth"),
    "workwear": ("americana", "heritage"),
    "gorpcore": ("outdoorsy", "hiking style"),
    "techwear": (),
    "streetwear": ("hypebeast",),
    "minimalist": ("minimalism", "capsule wardrobe"),
    "y2k": ("2000s",),
    "grunge": ("90s grunge",),
    "preppy": ("ivy style", "ivy league"),
    "western": ("cowboy core", "cowboycore"),
    "boho": ("bohemian",),
    "coquette": ("balletcore", "bows"),
    "blokecore": ("football shirt", "jersey core"),
    "dark academia": ("academia",),
    "avant-garde": ("avant garde", "archive fashion", "archival"),
    "athleisure": ("sporty", "gymwear"),
}

CATEGORIES = ("item", "color", "material", "aesthetic")


def vocab() -> dict[str, dict[str, tuple[str, ...]]]:
    """Category -> canonical term -> every surface form (canonical included)."""
    return {
        "item": {term: (term, *aliases) for term, (_, aliases) in ITEMS.items()},
        "color": {term: (term, *aliases) for term, (_, aliases) in COLORS.items()},
        "material": {term: (term, *aliases) for term, aliases in MATERIALS.items()},
        "aesthetic": {term: (term, *aliases) for term, aliases in AESTHETICS.items()},
    }


def slot_of(item: str) -> str:
    return ITEMS[item][0]


def hex_of(color: str) -> str:
    return COLORS[color][0]
