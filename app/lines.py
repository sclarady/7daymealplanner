"""Reads ingredient lines the way people write them, such as "1 1/2 cups milk, warmed". No window code in here."""
import re
import unicodedata

NUMBER_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "half": 0.5}
UNIT_WORDS = {
    "lb": "lb lbs pound pounds", "oz": "oz ounce ounces", "cup": "cup cups c", "tbsp": "tbsp tbsps tbs tablespoon tablespoons",
    "tsp": "tsp tsps teaspoon teaspoons", "can": "can cans tin tins", "jar": "jar jars",
    "pkg": "pkg pkgs package packages packet packets pack packs", "bag": "bag bags", "box": "box boxes",
    "bottle": "bottle bottles", "carton": "carton cartons", "container": "container containers", "loaf": "loaf loaves",
    "slice": "slice slices rasher rashers", "head": "head heads", "stalk": "stalk stalks rib ribs", "leaf": "leaf leaves",
    "clove": "clove cloves", "sprig": "sprig sprigs", "bunch": "bunch bunches", "handful": "handful handfuls",
    "stick": "stick sticks", "pinch": "pinch pinches", "dash": "dash dashes", "g": "g gram grams", "kg": "kg kilogram kilograms",
    "ml": "ml milliliter milliliters millilitre millilitres", "l": "l liter liters litre litres",
    "pint": "pint pints pt", "quart": "quart quarts qt",
}
UNIT_OF = {w: u for u, ws in UNIT_WORDS.items() for w in ws.split()}
IN_TSP = {"cup": 48, "tbsp": 3, "tsp": 1}
SIZES = {"small", "medium", "large", "big"}

# Words that say how a food is cut or sold, not which food it is.
JUST_DETAILS = set("""
    a of the about small medium large big extra jumbo fresh freshly frozen thawed ripe raw organic good quality lean plain
    chopped diced minced sliced shredded grated crushed crumbled cubed peeled seeded cored halved quartered trimmed drained
    rinsed beaten melted softened divided packed heaping level finely coarsely roughly thinly thickly thick thin cut
    boneless skinless bone skin on in half piece chunk strip cube ring room temperature cold warm optional petite each picked torn deseeded and
    unsalted salted low reduced sodium fat free percent store bought homemade favorite uncooked cooled washed
""".split())
# Kinds of a food that the shopping list can treat as the same thing.
KINDS = {
    "onion": "yellow white red sweet brown", "bell pepper": "green red yellow orange", "potato": "russet yukon gold red baking",
    "tomato": "roma plum", "lettuce": "iceberg romaine", "milk": "whole skim", "cheddar cheese": "sharp mild",
    "egg": "whole", "bread": "white wheat whole sandwich", "carrot": "whole", "rice": "white long grain", "sugar": "white granulated",
    "flour": "all purpose white", "oil": "olive vegetable canola cooking virgin", "brown sugar": "light dark",
    "butter": "", "chicken breast": "", "honey": "", "lemon": "whole", "lime": "whole", "vanilla": "pure",
    "mustard": "yellow prepared", "spinach": "baby", "parmesan cheese": "", "mushrooms": "white button",
}
KINDS = {food: set(kinds.split()) for food, kinds in KINDS.items()}
# Other names for foods the built-in meals use, in singular words.
ALSO_CALLED = {
    "salt": "salt and pepper", "kosher salt": "salt and pepper", "sea salt": "salt and pepper", "table salt": "salt and pepper",
    "pepper": "salt and pepper", "black pepper": "salt and pepper", "ground pepper": "salt and pepper",
    "ground black pepper": "salt and pepper", "salt and black pepper": "salt and pepper",
    "salt and ground black pepper": "salt and pepper", "kosher salt and black pepper": "salt and pepper",
    "hamburger": "ground beef", "hamburger meat": "ground beef", "ground chuck": "ground beef", "minced beef": "ground beef", "beef mince": "ground beef",
    "chuck roast": "beef roast", "beef chuck roast": "beef roast", "beef stew meat": "stew beef", "stew meat": "stew beef",
    "cheddar": "cheddar cheese", "mozzarella": "mozzarella cheese", "parmesan": "parmesan cheese", "swis cheese": "Swiss cheese",
    "chicken stock": "chicken broth", "beef stock": "beef broth", "vegetable stock": "vegetable broth",
    "macaroni": "elbow macaroni", "penne": "penne pasta", "celery stalk": "stalk celery", "vanilla extract": "vanilla",
    "ground cumin": "cumin", "ground cinnamon": "cinnamon", "maple syrup": "syrup", "corn starch": "cornstarch",
    "raw shrimp": "shrimp", "salmon": "salmon fillet", "marinara sauce": "spaghetti sauce", "mayo": "mayonnaise",
}

FISH = "fish salmon tuna cod tilapia halibut trout catfish haddock anchovy sardine mahi snapper swordfish flounder pollock bass"
SHELLFISH = "shellfish shrimp prawn crab lobster scallop clam mussel oyster crawfish crayfish squid calamari"
# What to look for in the wording of a person's own recipe. "|" goes between choices, and words may be in any order.
IN_WORDS = {
    "seafood": "|".join(("seafood " + FISH + " " + SHELLFISH).split()),
    "fish": "|".join(FISH.split()), "shellfish": "|".join(SHELLFISH.split()), "shrimp": "shrimp|prawn",
    "hamburger": "ground beef|hamburger|ground chuck|minced beef|beef mince", "chicken": "chicken", "turkey": "turkey",
    "beef": "steak|beef roast|chuck roast|stew beef|beef stew|brisket|sirloin|roast beef|short rib|beef strip",
    "pork": "pork|carnita", "ham": "ham|prosciutto", "bacon": "bacon|pancetta",
    "sausage": "sausage|chorizo|bratwurst|kielbasa|pepperoni|salami", "eggs": "egg",
    "beans": "black bean|kidney bean|white bean|refried bean|baked bean|pinto|navy bean|cannellini|chickpea|garbanzo",
    "nut": "nut|peanut|almond|walnut|pecan|cashew|pistachio|hazelnut|macadamia", "peanut": "peanut",
    "pasta": "pasta|spaghetti|macaroni|penne|noodle|lasagna|linguine|fettuccine|rigatoni|ziti|orzo|rotini",
}
IN_WORDS = {k: [set(choice.split()) for choice in v.split("|")] for k, v in IN_WORDS.items()}
OTHER_MEATS = set("beef lamb veal venison duck goose bison elk rabbit meat meatball".split())
NOT_THE_MAIN = set("broth stock bouillon soup seasoning gravy consomme".split())


def words(text):
    """Lower case words without plural endings, so "Tomatoes" matches "tomato"."""
    out = []
    for w in re.findall(r"[a-z]+", text.lower()):
        if w.endswith("oes"):
            w = w[:-2]
        elif w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def tidy(text):
    """One clean line, without the bullet or check box in front."""
    text = re.sub(r"\s+", " ", text.replace("\u2044", "/")).strip()
    return re.sub(r"^(?:[-*+\u2022\u00b7\u25aa\u25ab\u25cf\u25cb\u25a1\u25a2\u2610\u2013\u2014]\s*)+", "", text)


def tidy_step(text):
    """A step without its own number, since the recipe numbers them."""
    return re.sub(r"^(?:step\s*)?\d{1,2}\s*[.):]\s+", "", tidy(text), flags=re.I)


NUMBER = r"(?:\d+\s*/\s*\d+|\d*\.\d+|\d+)"
AMOUNT = re.compile(r"(%s)(?:(?:\s+|\s*-\s*)(\d+\s*/\s*\d+))?" % NUMBER)


def number(text):
    top, _, bottom = text.partition("/")
    return float(top) / float(bottom) if bottom else float(top)


def read_amount(text):
    """(amount or None, the rest) of "1 1/2 cups milk". For "2 to 3" it is the larger one, so nobody runs short."""
    plain = ""
    for ch in text:
        if unicodedata.category(ch) == "No" and "/" in unicodedata.normalize("NFKC", ch).replace("\u2044", "/"):
            ch = " " + unicodedata.normalize("NFKC", ch).replace("\u2044", "/") + " "
        plain += ch
    plain = re.sub(r"\s+", " ", plain).strip()
    plain = re.sub(r"^(?:about|approximately|heaping|rounded|scant|generous)\s+(?=[\d.])", "", plain, flags=re.I)

    def one(at):
        m = AMOUNT.match(plain, at)
        if not m:
            return None, at
        try:
            return number(m.group(1)) + (number(m.group(2)) if m.group(2) else 0), m.end()
        except ZeroDivisionError:
            return None, at
    qty, end = one(0)
    if qty is None:
        first, _, rest = plain.partition(" ")
        if first.lower() in NUMBER_WORDS and rest:
            return NUMBER_WORDS[first.lower()], rest
        return None, plain
    to = re.compile(r"\s*(?:-|\u2013|\u2014|to\b|or\b)\s*(?=[\d.])").match(plain, end)
    if to:
        second, after = one(to.end())
        # "1 - 8 ounce package" is one package, not one to eight.
        if second is not None and second > qty and not re.match(r"[\s-]*(?:oz|ounce)", plain[after:], re.I):
            qty, end = second, after
    return qty, plain[end:].strip()


def read_unit(text):
    """(unit or None, the rest). Moves a package size behind the unit: "(15 oz) can beans" is "can", "(15 oz) beans"."""
    text = re.sub(r"^x\s*(?=\d)", "", text)          # "2 x 400g tins"
    size = re.match(r"^-?\s*(\([^)]*\)|\d+(?:\.\d+)?[\s-]*(?:oz|ounces?|lbs?|pounds?|g|grams?)\b\.?)\s*(?=\S)", text, re.I)
    note, rest = (size.group(1), text[size.end():]) if size else ("", text)
    parts = rest.split(" ", 2)
    skip = 1 if len(parts) > 2 and parts[0].lower() in SIZES else 0
    raw = parts[skip].rstrip(".,") if len(parts) > skip else ""
    unit = {"T": "tbsp", "t": "tsp"}.get(raw) or UNIT_OF.get(raw.lower())
    tail = rest.split(" ", skip + 1)[skip + 1:]
    if not unit or not tail:
        return None, text
    if note and not note.startswith("("):
        note = "(%s)" % note
    return unit, " ".join(x for x in (note, re.sub(r"^of ", "", tail[0])) if x)


def food_name(text, foods):
    """The food in the wording. One of the built-in foods if it is one, so the shopping list adds up."""
    text = re.sub(r"\([^)]*\)?", " ", text)
    by_words = {" ".join(words(f)): f for f in foods}
    parts = [p.strip() for p in re.split(r"[,;]| - ", text)]
    parts = [p for p in parts if set(words(p)) - JUST_DETAILS] or [text]
    part = re.split(r"\b(?:or|for|to taste|to serve|such as|like|plus|cut into|at room|as needed|if needed)\b", parts[0], flags=re.I)
    part = next((p for p in part if set(words(p)) - JUST_DETAILS), parts[0])
    all_words = [w for w in words(part) if w != "freshly"]
    while len(all_words) > 1 and all_words[-1] in JUST_DETAILS:
        all_words.pop()
    for i in range(len(all_words)):
        key = " ".join(all_words[i:])
        food = by_words.get(key) or ALSO_CALLED.get(key)
        if food and set(all_words[:i]) <= JUST_DETAILS | KINDS.get(food, set()):
            return food
    kept = [w for w in re.findall(r"[^\W\d_][\w'\u2019-]*", part)
            if not set(words(w)) or not set(words(w)) <= JUST_DETAILS]
    while kept and kept[-1].lower() in ("and", "of", "with"):
        kept.pop()
    return " ".join(kept).lower() or " ".join(text.split()).lower()


def read_line(text, foods):
    """(amount or None, unit or None, wording, food) of one ingredient line."""
    qty, rest = read_amount(text)
    unit, after = read_unit(rest)
    if qty is not None:
        rest = after
    elif unit in ("pinch", "dash", "handful", "bunch"):     # "Dash pepper"
        qty, rest = 1, after
    else:
        unit = None
    if unit in IN_TSP:
        more = re.match(r"^(?:plus|\+|and)\s+(?=[\d\u00bc-\u00be\u2150-\u215e])", rest, re.I)
        if more:
            qty2, rest2 = read_amount(rest[more.end():])
            unit2, rest2 = read_unit(rest2)
            if qty2 and unit2 in IN_TSP:
                qty, rest = qty + qty2 * IN_TSP[unit2] / IN_TSP[unit], rest2
    name = food_name(rest, foods)
    if words(name) == ["garlic", "clove"]:
        name, unit = "garlic", unit or "clove"
    if name == "tomato" and unit in ("can", "jar"):
        name = "canned tomatoes"
    return qty, unit, rest, name


def mentions(text, choices):
    have = set(words(text))
    return any(c and c <= have for c in choices)


def main_items(lines, keys, serves):
    """Which main items (hamburger, chicken...) a recipe is built on, from its ingredient lines."""
    solid = [l for l in lines if not set(words(l)) & NOT_THE_MAIN]
    found = [k for k in keys if k not in ("eggs", "beans", "meatless") and any(mentions(l, IN_WORDS[k]) for l in solid)]
    if found or any(set(words(l)) & OTHER_MEATS for l in solid):
        return found
    eggs = sum(read_amount(l)[0] or 0 for l in solid if mentions(l, IN_WORDS["eggs"]) and "noodle" not in words(l))
    found = ["eggs"] if eggs >= serves else []
    if any(mentions(l, IN_WORDS["beans"]) for l in solid):
        found.append("beans")
    return found + ["meatless"]
