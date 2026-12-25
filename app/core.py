"""Meal data and planning rules. No window code in here."""
import json
import math
import os
import random
import re
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

from lines import IN_WORDS, main_items, mentions, read_line, tidy, tidy_step, words

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MEALS = ["Breakfast", "Lunch", "Dinner"]
MAX_PICKS = 7
WRITTEN_FOR = 4         # how many people the recipes in meals.txt feed
MOST_PEOPLE = 20

# key -> (label on the button, ingredients it covers)
MAINS = OrderedDict([
    ("hamburger", ("Hamburger", ["ground beef"])),
    ("chicken", ("Chicken", ["chicken breast", "chicken thigh", "chicken drumstick", "cooked chicken"])),
    ("turkey", ("Turkey", ["ground turkey", "sliced turkey", "cooked turkey", "turkey breast"])),
    ("beef", ("Steak or roast", ["steak", "beef roast", "stew beef", "sliced roast beef"])),
    ("pork", ("Pork", ["pork chop", "pork roast", "pork tenderloin", "pulled pork"])),
    ("ham", ("Ham", ["ham"])),
    ("bacon", ("Bacon", ["bacon"])),
    ("sausage", ("Sausage", ["breakfast sausage", "smoked sausage", "Italian sausage"])),
    ("fish", ("Fish or tuna", ["salmon fillet", "white fish fillet", "tuna", "fish sticks", "canned salmon"])),
    ("shrimp", ("Shrimp", ["shrimp"])),
    ("eggs", ("Eggs", ["egg"])),
    ("beans", ("Beans", ["black beans", "kidney beans", "white beans", "refried beans", "baked beans"])),
    ("meatless", ("No meat", [])),
])
MEATS = ["hamburger", "chicken", "turkey", "beef", "pork", "ham", "bacon", "sausage", "fish", "shrimp"]

EXTRAS = OrderedDict([
    ("Bread", ["bread"]),
    ("Buns or rolls", ["hamburger bun", "hoagie roll"]),
    ("Tortillas", ["flour tortilla", "corn tortilla"]),
    ("Pasta", ["spaghetti", "elbow macaroni", "penne pasta", "egg noodles", "lasagna noodle"]),
    ("Rice", ["rice"]),
    ("Potatoes", ["potato"]),
    ("Cheese", ["cheddar cheese", "mozzarella cheese", "parmesan cheese", "Swiss cheese", "American cheese"]),
    ("Milk", ["milk"]),
    ("Sour cream", ["sour cream"]),
    ("Onions", ["onion"]),
    ("Bell peppers", ["bell pepper"]),
    ("Tomatoes", ["tomato"]),
    ("Lettuce", ["lettuce"]),
    ("Carrots", ["carrot"]),
    ("Broccoli", ["broccoli"]),
    ("Green beans", ["green beans"]),
    ("Mushrooms", ["mushrooms"]),
    ("Corn or peas", ["corn", "peas", "ear of corn"]),
    ("Canned tomatoes", ["diced tomatoes", "tomato sauce"]),
    ("Spaghetti sauce", ["spaghetti sauce"]),
    ("Cream soup", ["cream of mushroom soup", "cream of chicken soup"]),
    ("Broth", ["beef broth", "chicken broth", "vegetable broth"]),
    ("Salsa", ["salsa"]),
    ("Pancake mix", ["pancake mix"]),
])

# Things most kitchens keep on hand. They never count as "you also need".
STAPLES = {
    "salt and pepper", "oil", "butter", "flour", "sugar", "brown sugar", "garlic powder",
    "chili powder", "cumin", "Italian seasoning", "paprika", "cinnamon", "ketchup", "mustard",
    "mayonnaise", "soy sauce", "Worcestershire sauce", "honey", "cornstarch", "vanilla", "syrup",
}

AISLES = OrderedDict([
    ("Meat and fish", [i for k in MEATS for i in MAINS[k][1] if i not in ("tuna", "canned salmon")]),
    ("Fruit and vegetables", [
        "potato", "sweet potato", "onion", "bell pepper", "tomato", "lettuce", "carrot", "stalk celery", "celery",
        "broccoli", "green beans", "mushrooms", "spinach", "cabbage", "coleslaw mix", "ear of corn", "lemon", "lime",
        "apple", "banana", "strawberries"]),
    ("Dairy and eggs", [
        "egg", "milk", "sour cream", "cream cheese", "ricotta cheese", "yogurt", "cheddar cheese",
        "mozzarella cheese", "parmesan cheese", "Swiss cheese", "American cheese", "biscuit dough", "pie crust"]),
    ("Bread", ["bread", "hamburger bun", "hoagie roll", "flour tortilla", "corn tortilla", "bagel",
               "English muffin", "pizza crust"]),
    ("Frozen", ["frozen hash browns", "frozen waffle", "frozen mixed vegetables", "tater tots", "corn", "peas"]),
])
OTHER_AISLE = "Cans, boxes and jars"
# Where foods go that only a person's own recipes use, by the last word that fits.
AISLE_WORDS = {
    "Meat and fish": "beef steak chicken turkey pork lamb veal venison ham bacon sausage chorizo fish salmon cod tilapia "
                     "shrimp crab scallop roast rib brisket sirloin meatball",
    "Fruit and vegetables": "garlic ginger parsley cilantro basil dill mint avocado cucumber zucchini squash kale cauliflower "
                            "asparagus eggplant jalape radish leek shallot scallion onion pepper tomato potato lettuce cabbage "
                            "orange berry blueberry raspberry grape peach pear mango melon mushroom sprout beet turnip chive "
                            "rosemary thyme sage carrot celery lemon lime apple banana spinach arugula",
    "Dairy and eggs": "cheese cream buttermilk milk yogurt margarine feta egg half",
    "Bread": "bread bun roll tortilla pita baguette bagel",
}
AISLE_WORDS = {a: set(w.split()) for a, w in AISLE_WORDS.items()}
NOT_FRESH = set("dried powder canned can sauce paste broth stock soup mix seasoning juice extract coconut almond evaporated "
                "condensed".split())


def aisle_of(name):
    for aisle, foods in AISLES.items():
        if name in foods:
            return aisle
    want = words(name)
    if "frozen" in want:
        return "Frozen"
    if not set(want) & NOT_FRESH:
        for w in reversed(want):
            for aisle, some in AISLE_WORDS.items():
                if w in some:
                    return aisle
    return OTHER_AISLE


UNITS = {"lb", "oz", "cup", "tbsp", "tsp", "can", "jar", "pkg", "bag", "box", "slice", "head", "stalk", "leaf"}
UNIT_PLURAL = {"cup": "cups", "can": "cans", "jar": "jars", "pkg": "packages", "bag": "bags", "box": "boxes",
               "slice": "slices", "head": "heads", "stalk": "stalks", "leaf": "leaves",
               "bottle": "bottles", "carton": "cartons", "container": "containers", "loaf": "loaves", "clove": "cloves",
               "sprig": "sprigs", "bunch": "bunches", "handful": "handfuls", "stick": "sticks", "pinch": "pinches",
               "dash": "dashes", "l": "liters", "pint": "pints", "quart": "quarts"}
UNIT_SINGULAR = {"pkg": "package", "l": "liter"}
PLURALS = {"tomato": "tomatoes", "potato": "potatoes", "sweet potato": "sweet potatoes", "ear of corn": "ears of corn"}
FRACTIONS = {0.25: "1/4", 0.33: "1/3", 0.5: "1/2", 0.67: "2/3", 0.75: "3/4"}


# Foods to leave out with one click: key -> (label, ingredients)
LEAVE_OUT = OrderedDict([("seafood", ("Seafood (fish and shrimp)", MAINS["fish"][1] + MAINS["shrimp"][1]))])
LEAVE_OUT.update((k, v) for k, v in MAINS.items() if k not in ("fish", "shrimp", "meatless"))
# Everyday words that cover more than the ingredient names say.
WORD_GROUPS = {
    "fish": MAINS["fish"][1], "shellfish": ["shrimp"], "beef": MAINS["hamburger"][1] + MAINS["beef"][1],
    "pasta": EXTRAS["Pasta"], "nut": ["peanut butter", "granola"], "peanut": ["peanut butter"],
    "potato": ["potato", "sweet potato", "frozen hash browns", "tater tots"], "pepper": ["bell pepper"],
    "butter": ["butter"],
}


def up(n, step):
    """Round up to a step, forgiving tiny arithmetic leftovers."""
    return math.ceil(n / step - 0.001) * step


def near(n):
    """The closest amount a measuring cup or spoon can do."""
    whole = int(n)
    return whole + min([0, 1] + list(FRACTIONS), key=lambda f: abs(f - (n - whole)))


def scaled(qty, unit, people, serves=WRITTEN_FOR):
    """(amount, unit) of a recipe amount for this many people, in sizes you can really measure or buy."""
    if qty is None or people == serves:
        return qty, unit
    qty = qty * people / serves
    if unit == "cup" and qty < 0.24:
        qty, unit = qty * 16, "tbsp"
    if unit == "tbsp" and qty < 0.9:
        qty, unit = qty * 3, "tsp"
    if unit in ("cup", "tbsp", "tsp"):
        return max(0.25, near(qty)), unit
    if unit in ("lb", "kg", "l"):
        return up(qty, 0.25), unit
    if unit in ("can", "jar", "pkg", "bag", "box", "head", "stick", "pint", "quart", "bunch"):
        return up(qty, 0.5), unit
    return up(qty, 1), unit


def number_text(n):
    whole = int(n + 0.005)
    part = n - whole
    if part < 0.02:
        return str(whole)
    near = min(FRACTIONS, key=lambda f: abs(f - part))
    return ("%d %s" % (whole, FRACTIONS[near])) if whole else FRACTIONS[near]


class Ingredient:
    heading = False

    def __init__(self, text):
        m = re.match(r"^(\d*\.?\d+)\s+(.*)$", text.strip())
        self.qty, rest = (float(m.group(1)), m.group(2)) if m else (None, text.strip())
        first, _, tail = rest.partition(" ")
        self.unit = first if m and first in UNITS and tail else None
        self.name = tail if self.unit else rest

    @property
    def staple(self):
        return self.name in STAPLES

    def text(self, people=WRITTEN_FOR, serves=WRITTEN_FOR):
        qty, unit = scaled(self.qty, self.unit, people, serves)
        return amount_text(qty, unit, self.name)


# Spices and such are measured in these, and most kitchens have them.
SPICE_UNITS = {"tsp", "pinch", "dash"}
MORE_STAPLES = {"baking powder", "baking soda", "vinegar", "onion powder", "oregano", "nutmeg", "bay leaf", "bay leaves"}


class OwnIngredient(Ingredient):
    """A line of a person's own recipe. It keeps their wording and works out which food it is."""

    def __init__(self, line, foods):
        self.line = line
        self.heading = line.endswith(":")       # such as "For the sauce:"
        self.qty, self.unit, self.rest, self.name = (None, None, line, "") if self.heading else read_line(line, foods)
        self.known = self.name in foods

    @property
    def staple(self):
        return (self.name in STAPLES or self.name in MORE_STAPLES or self.heading or self.water
                or (self.unit in SPICE_UNITS and not self.known))

    @property
    def water(self):
        return words(self.name)[-1:] == ["water"]

    def text(self, people=WRITTEN_FOR, serves=WRITTEN_FOR):
        if self.qty is None or people == serves:
            return self.line
        qty, unit = scaled(self.qty, self.unit, people, serves)
        if unit:
            unit = UNIT_PLURAL.get(unit, unit) if qty > 1 else UNIT_SINGULAR.get(unit, unit)
        return " ".join(x for x in (number_text(qty), unit, self.rest) if x)


# Foods bought by the piece, so lists can say "potatoes" and not "potato".
PIECES = {"egg", "potato", "sweet potato", "onion", "bell pepper", "tomato", "carrot", "lemon", "lime", "apple",
          "banana", "ear of corn", "hamburger bun", "hoagie roll", "flour tortilla", "corn tortilla", "bagel",
          "English muffin", "frozen waffle", "lasagna noodle", "pork chop",
          "pie crust", "pizza crust"}


def list_name(name):
    return PLURALS.get(name, name + "s") if name in PIECES else name


def amount_text(qty, unit, name):
    if qty is None:
        return name
    if unit:
        word = UNIT_PLURAL.get(unit, unit) if qty > 1 else UNIT_SINGULAR.get(unit, unit)
        return "%s %s %s" % (number_text(qty), word, name)
    if qty > 1 and not name.endswith("s"):
        name = PLURALS.get(name, name + "s")
    return "%s %s" % (number_text(qty), name)


class Meal:
    own = False
    serves = WRITTEN_FOR
    link = ""

    def __init__(self, name, when, mains, minutes, ingredients, steps):
        self.name, self.when, self.mains, self.minutes = name, when, mains, minutes
        self.ingredients, self.steps = ingredients, steps

    def missing(self, have):
        return [i.name for i in self.ingredients if not i.staple and i.name not in have]

    def uses(self, foods):
        return {i.name for i in self.ingredients} & set(foods)

    @property
    def time_text(self):
        if not self.minutes:
            return ""
        if self.minutes < 90:
            return "%d minutes" % self.minutes
        return "%s hours" % number_text(round(self.minutes / 60 * 2) / 2)


LONGEST_NAME = 80
MOST_MINUTES = 2880
MOST_SERVED = 100


class OwnMeal(Meal):
    """A recipe the person saved. data is what gets written to the file, exactly as they typed it."""
    own = True

    def __init__(self, data, foods):
        lines = [l for l in map(tidy, data["ingredients"]) if l]
        super().__init__(data["name"], [m for m in MEALS if m in data["when"]], [], data["minutes"],
                         [OwnIngredient(l, foods) for l in lines], [s for s in map(tidy_step, data["steps"]) if s])
        self.data, self.serves, self.link = data, data["serves"], data["link"]
        self.mains = main_items([i.line for i in self.ingredients if not i.heading], MAINS, self.serves)

    def missing(self, have):
        return list(OrderedDict.fromkeys(super().missing(have)))


def good_recipe(data):
    """A recipe from the file with anything odd put right, or None if it can't be used."""
    if not isinstance(data, dict) or not isinstance(data.get("name"), str) or not data["name"].strip():
        return None

    def strings(key):
        value = data.get(key)
        return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

    def whole(key, least, most, other):
        value = data.get(key)
        return value if type(value) is int and least <= value <= most else other
    return {"name": " ".join(data["name"].split())[:LONGEST_NAME], "when": [m for m in MEALS if m in strings("when")] or ["Dinner"],
            "minutes": whole("minutes", 0, MOST_MINUTES, 0), "serves": whole("serves", 1, MOST_SERVED, WRITTEN_FOR),
            "ingredients": strings("ingredients"), "steps": strings("steps"),
            "link": data["link"] if isinstance(data.get("link"), str) and re.match(r"https?://", data["link"], re.I) else ""}


def read_saved(path):
    """What was saved in a file, or {}. A damaged file is kept under another name instead of being written over."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        try:
            path.replace(path.with_suffix(".damaged.json"))
        except OSError:
            pass
    return {}


def write_saved(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(path))
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


BACKUP_APP = "seven-day-meals"
BACKUP_FORMAT = 1       # raise this only when older versions could not read the new backups


class BackupError(ValueError):
    """Says in plain words why a backup can't be used."""


def read_backup(path):
    """What is in a backup file, checked. BackupError if it is damaged or something else. Changes nothing."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError:
        raise BackupError("That file could not be opened.")
    except (ValueError, RecursionError):
        raise BackupError("That file is damaged, or it is not a backup from this program.")
    if not isinstance(data, dict) or data.get("app") != BACKUP_APP or type(data.get("backup")) is not int:
        raise BackupError("That file is not a backup from this program.")
    if data["backup"] > BACKUP_FORMAT:
        raise BackupError("That backup is from a newer version of this program. Install the newest version, then try again.")
    plan, book = data.get("plan"), data.get("book")
    if not (isinstance(plan, dict) and isinstance(plan.get("week"), dict) and isinstance(book, dict)
            and isinstance(book.get("favorites"), list) and all(isinstance(n, str) for n in book["favorites"])
            and isinstance(book.get("recipes"), list) and all(map(good_recipe, book["recipes"]))):
        raise BackupError("That backup is damaged.")
    return data


def load_meals(path):
    letters = {m[0]: m for m in MEALS}
    meals = OrderedDict()
    text = Path(path).read_text(encoding="utf-8")
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.splitlines() if l.strip() and not l.startswith("#")]
        if not lines:
            continue
        try:
            name, when, mains, minutes = [p.strip() for p in lines[0].lstrip("= ").split("|")]
            meal = Meal(name, [letters[c] for c in when], [m.strip() for m in mains.split(",")], int(minutes),
                        [Ingredient(i) for i in lines[1].split(";") if i.strip()], lines[2:])
            if not set(meal.mains) <= set(MAINS) or not meal.steps or name in meals:
                raise ValueError("bad main item, no steps, or a repeated name")
        except (ValueError, KeyError, IndexError) as err:
            raise ValueError("Problem in the meals file near: %s (%s)" % (lines[0], err))
        meals[name] = meal
    return meals


class Planner:
    """Everything the user has chosen, saved after every change."""

    def __init__(self, meals, save_path):
        self.built_in = meals
        self.path = Path(save_path)
        # A file of its own, so starting a fresh plan or going back to an older version can't lose recipes.
        self.book_path = self.path.with_name("recipes.json")
        self.built_in_foods = {i.name for m in meals.values() for i in m.ingredients}
        self.use(read_saved(self.path), read_saved(self.book_path))

    def use(self, plan, book):
        """Start from what was saved, leaving out anything odd in it."""
        self.meals = OrderedDict(self.built_in)     # and the user's own
        self.favorites = []     # names of meals
        self.mains, self.extras, self.picks, self.got = [], [], [], []
        self.people = WRITTEN_FOR
        self.leave_out = []     # keys from LEAVE_OUT, or words the user typed
        self.items = []         # the user's own items: {"name": ..., "like": a MAINS or EXTRAS key, or ""}
        self.items_on = []      # names of the ones on hand now
        self.load_book(book)
        self.week = {d: {m: None for m in MEALS} for d in DAYS}
        self.load(plan)

    # saving -----------------------------------------------------------------
    def load(self, data):
        def strings(key):
            value = data.get(key)
            return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
        self.mains = [m for m in strings("mains") if m in MAINS]
        self.extras = [e for e in strings("extras") if e in EXTRAS]
        self.got = strings("got")
        people = data.get("people")
        if type(people) is int and 1 <= people <= MOST_PEOPLE:
            self.people = people
        self.leave_out = [x for x in strings("leave_out") if x in LEAVE_OUT or words(x)]
        items = data.get("items")
        for i in items if isinstance(items, list) else []:
            if isinstance(i, dict) and isinstance(i.get("name"), str) and i.get("like") in ["", *MAINS, *EXTRAS]:
                self.items.append({"name": i["name"], "like": i["like"]})
        self.items_on = [n for n in strings("items_on") if n in [i["name"] for i in self.items]]
        picks = data.get("picks")
        for p in picks if isinstance(picks, list) else []:
            if isinstance(p, list) and len(p) == 2 and self._fits(p[1], p[0]) and len(self.picks) < MAX_PICKS:
                self.picks.append((p[0], p[1]))
        week = data.get("week")
        for d in DAYS:
            for m in MEALS:
                row = week.get(d) if isinstance(week, dict) else None
                name = row.get(m) if isinstance(row, dict) else None
                if isinstance(name, str) and name in self.meals:
                    self.week[d][m] = name

    def _fits(self, name, meal):
        return isinstance(name, str) and name in self.meals and meal in self.meals[name].when

    def plan_data(self):
        return {
            "mains": self.mains, "extras": self.extras, "picks": self.picks, "got": self.got, "week": self.week,
            "people": self.people, "leave_out": self.leave_out, "items": self.items, "items_on": self.items_on,
        }

    def save(self):
        write_saved(self.path, self.plan_data())

    # backups ------------------------------------------------------------------
    def backup_data(self):
        return {"app": BACKUP_APP, "backup": BACKUP_FORMAT, "plan": self.plan_data(), "book": self.book_data()}

    def back_up(self, path):
        """Put the plan, favorites and recipes in one file."""
        path = Path(path)
        if path.resolve().parent == self.path.resolve().parent:
            raise BackupError("The program keeps its own files in that folder. Pick another one, such as Documents.")
        write_saved(path, self.backup_data())

    def restore(self, data):
        """Replace everything with what read_backup gave. Returns where a backup of what was here before is.
        OSError if it can't be saved, and then everything stays as it was."""
        name = "before-restore-" + datetime.now().strftime("%Y-%m-%d-%H%M%S")
        kept, n = self.path.with_name(name + ".json"), 2
        while kept.exists():
            kept, n = self.path.with_name("%s-%d.json" % (name, n)), n + 1
        write_saved(kept, self.backup_data())
        before = read_backup(kept)
        self.use(data["plan"], data["book"])
        try:
            self.save_book()
            self.save()
        except OSError:
            self.use(before["plan"], before["book"])
            try:
                self.save_book()
                self.save()
            except OSError:
                pass
            raise
        return kept

    # favorites and the user's own recipes ---------------------------------------
    def load_book(self, data):
        saved = data.get("recipes")
        for r in saved if isinstance(saved, list) else []:
            r = good_recipe(r)
            if r:
                name, n = r["name"], 2
                while self.name_taken(r["name"]):       # a newer version may have a built-in meal with this name
                    r["name"] = "%s (%d)" % (name, n)
                    n += 1
                self.meals[r["name"]] = OwnMeal(r, self.built_in_foods)
        favorites = data.get("favorites")
        for n in favorites if isinstance(favorites, list) else []:
            if isinstance(n, str) and n in self.meals and n not in self.favorites:
                self.favorites.append(n)
        self.list_foods()

    def book_data(self):
        return {"favorites": self.favorites, "recipes": [m.data for m in self.own_meals()]}

    def save_book(self):
        write_saved(self.book_path, self.book_data())

    def list_foods(self):
        self.foods = sorted({i.name for m in self.meals.values() for i in m.ingredients if i.name}, key=str.lower)

    def own_meals(self):
        return [m for m in self.meals.values() if m.own]

    def name_taken(self, name, but=None):
        return any(n.lower() == name.lower() for n in self.meals if n != but)

    def set_favorite(self, name, on):
        if on and name not in self.favorites:
            self.favorites.append(name)
        elif not on and name in self.favorites:
            self.favorites.remove(name)

    def save_recipe(self, data, old=None):
        """Add a recipe, or change the one called old. A new one goes in the favorites. The name must not be taken."""
        data = good_recipe(data)
        name = data["name"]
        meal = OwnMeal(data, self.built_in_foods)
        if old:
            self.meals = OrderedDict((name, meal) if n == old else (n, m) for n, m in self.meals.items())
            self.favorites = [name if n == old else n for n in self.favorites]
            self.picks = [(w, name if n == old else n) for w, n in self.picks if n != old or w in meal.when]
            for row in self.week.values():
                for m in MEALS:
                    row[m] = name if row[m] == old else row[m]
        else:
            self.meals[name] = meal
            self.set_favorite(name, True)
        self.list_foods()
        return name

    def delete_recipe(self, name):
        del self.meals[name]
        self.set_favorite(name, False)
        self.picks = [p for p in self.picks if p[1] != name]
        for row in self.week.values():
            for m in MEALS:
                row[m] = None if row[m] == name else row[m]
        self.list_foods()

    def saved_meals(self, when=None, text="", own=False):
        """The favorites, or all of the user's own recipes, that fit a meal and the words typed."""
        want = text.lower().split()
        found = [m for m in (self.own_meals() if own else [self.meals[n] for n in self.favorites]) if not when or when in m.when]

        def fits(m):
            about = " ".join([m.name] + [i.line if m.own else i.name for i in m.ingredients]).lower()
            return all(w in about for w in want)
        return sorted(filter(fits, found), key=lambda m: m.name.lower())

    # ideas ------------------------------------------------------------------
    def have(self):
        items = set()
        for m in self.mains:
            items.update(MAINS[m][1])
        for e in self.extras:
            items.update(EXTRAS[e])
        for i in self.items_in_use():
            items.update(self.covered(i["like"]) if i["like"] else self.foods_ending(i["name"]))
        return items

    def ideas(self, when):
        have = self.have()
        mains = set(self.mains) | {i["like"] for i in self.items_in_use() if i["like"] in MAINS}
        found = [m for m in self.meals.values()
                 if when in m.when and (not mains or set(m.mains) & mains) and not self.is_left_out(m)]
        return sorted(found, key=lambda m: (len(m.missing(have)), -len(m.uses(have)), m.minutes or 999, m.name))

    # things to leave out ------------------------------------------------------
    def foods_named(self, text):
        """Ingredients meant by a word such as "mushrooms" or "cheese"."""
        want = words(text)
        if not want:
            return []
        if len(want) == 1 and want[0] in WORD_GROUPS:
            return WORD_GROUPS[want[0]]
        return [f for f in self.foods if f != "salt and pepper" and set(want) <= set(words(f))]

    def foods_left_out(self):
        out = set()
        for x in self.leave_out:
            out.update(LEAVE_OUT[x][1] if x in LEAVE_OUT else self.foods_named(x))
        return out

    def is_left_out(self, meal):
        """Does this meal use something the user leaves out? Own recipes go by their wording too, to be careful."""
        if not self.leave_out:
            return False
        if meal.uses(self.foods_left_out()):
            return True
        if not meal.own:
            return False
        look_for = [set(words(f)) for f in self.foods_left_out()]
        for x in self.leave_out:
            typed = words(x)
            look_for += [set(typed)] + IN_WORDS.get(x, []) + (IN_WORDS.get(typed[0], []) if len(typed) == 1 else [])
        return any(mentions(line, look_for) for line in [meal.name] + [i.line for i in meal.ingredients])

    def add_leave_out(self, text):
        """Leave out a typed food. Returns False when no meal uses it."""
        want = words(text)
        key = next((k for k, v in LEAVE_OUT.items() if want and want in (words(k), words(v[0]))), None)
        if not key and not self.foods_named(text):
            return False
        key = key or " ".join(text.lower().split())
        if key not in self.leave_out:
            self.leave_out.append(key)
        self.drop_left_out()
        return True

    def drop_left_out(self):
        """Unpick anything that is now left out. Meals already in the week stay until the user agrees."""
        self.mains = [m for m in self.mains if not self.hidden(m)]
        self.extras = [e for e in self.extras if not self.hidden(e)]
        self.picks = [p for p in self.picks if not self.is_left_out(self.meals[p[1]])]

    def hidden(self, key):
        foods = self.covered(key)
        return bool(foods) and set(foods) <= self.foods_left_out()

    def week_left_out(self):
        return [(d, m, n) for d, m, n in self.planned() if self.is_left_out(self.meals[n])]

    # the user's own items -------------------------------------------------------
    @staticmethod
    def covered(key):
        return MAINS[key][1] if key in MAINS else EXTRAS.get(key, [])

    def foods_ending(self, text):
        """Ingredients an item on hand can stand for: "noodles" is egg noodles, but "beef" is not beef broth."""
        want = words(text)
        return [f for f in self.foods if want and words(f)[-len(want):] == want and f != "salt and pepper"]

    def items_in_use(self):
        return [i for i in self.items if i["name"] in self.items_on and not self.hidden(i["like"])]

    def add_item(self, name, like=""):
        name = " ".join(name.split())
        self.remove_item(name)
        self.items.append({"name": name, "like": like})
        self.items_on.append(name)

    def remove_item(self, name):
        self.items = [i for i in self.items if i["name"].lower() != name.lower()]
        self.items_on = [n for n in self.items_on if n.lower() != name.lower()]

    def swaps(self, foods):
        """[(user's item, ingredient it replaces)] for these ingredients."""
        real = set()
        for k in self.mains + self.extras:
            real.update(self.covered(k))
        return [(i["name"], f) for i in self.items_in_use() if i["like"]
                for f in foods if f in self.covered(i["like"]) and f not in real]

    # picks ------------------------------------------------------------------
    def toggle_pick(self, when, name):
        """Returns False when there is no room for another pick."""
        if (when, name) in self.picks:
            self.picks.remove((when, name))
        elif len(self.picks) >= MAX_PICKS:
            return False
        else:
            self.picks.append((when, name))
        return True

    def pick_for_me(self, when, count, rng=random):
        """Pick up to count new ideas, leaning toward what is on hand. Returns how many were picked."""
        used = {n for _, n in self.picks} | {n for row in self.week.values() for n in row.values() if n}
        count = min(count, MAX_PICKS - len(self.picks))
        pool = [m for m in self.ideas(when) if m.name not in used]
        pool = pool[:max(8, count * 2)]
        chosen = rng.sample(pool, min(count, len(pool)))
        self.picks += [(when, m.name) for m in chosen]
        return len(chosen)

    def add_picks_to_week(self, start_day):
        """Put picks on the next open days, never over a meal that is already there. Returns (placed, left over)."""
        first = DAYS.index(start_day)
        order = DAYS[first:] + DAYS[:first]
        placed, left = 0, []
        for when, name in self.picks:
            day = next((d for d in order if not self.week[d][when]), None)
            if day:
                self.week[day][when] = name
                placed += 1
            else:
                left.append((when, name))
        self.picks = left
        return placed, len(left)

    def swap(self, day, when, rng=random):
        """Replace one meal with a different idea. Returns False when there is no other idea."""
        used = {n for row in self.week.values() for n in row.values() if n}
        pool = [m for m in self.ideas(when) if m.name not in used]
        if not pool:
            return False
        self.week[day][when] = rng.choice(pool[:10]).name
        return True

    def planned(self):
        return [(d, m, self.week[d][m]) for d in DAYS for m in MEALS if self.week[d][m]]

    def clear_week(self):
        self.week = {d: {m: None for m in MEALS} for d in DAYS}
        self.got = []

    # shopping ---------------------------------------------------------------
    def shopping(self):
        """Returns ({aisle: [(name, text)]}, [things on hand], [staples])."""
        totals, staples = OrderedDict(), set()
        for _, _, name in self.planned():
            meal = self.meals[name]
            for i in meal.ingredients:
                if meal.own and (i.heading or i.water):
                    continue
                if i.staple:
                    staples.add(i.name)
                else:
                    units = totals.setdefault(i.name, OrderedDict())
                    units[i.unit] = units.get(i.unit, 0) + (i.qty or 0) * self.people / meal.serves
        have = self.have()
        aisles = OrderedDict((a, []) for a in list(AISLES) + [OTHER_AISLE])
        on_hand = []
        for name, units in totals.items():
            parts = []
            for unit, qty in units.items():
                if not qty:
                    continue            # "lettuce, for serving" has no amount
                if unit in ("cup", "tbsp", "tsp"):
                    qty = max(0.25, near(qty))
                else:
                    qty = up(qty, 0.25 if unit in ("lb", "kg", "l") else 1)
                if unit:
                    word = UNIT_PLURAL.get(unit, unit) if qty > 1 else UNIT_SINGULAR.get(unit, unit)
                    parts.append("%s %s" % (number_text(qty), word))
                else:
                    parts.append(number_text(qty))
            label = list_name(name)
            label = label[0].upper() + label[1:]
            line = "%s (%s)" % (label, " + ".join(parts)) if parts else label
            if name in have:
                for item, _ in self.swaps([name])[:1]:
                    line += ", using your " + item.lower()
                on_hand.append((name, line))
            else:
                aisles[aisle_of(name)].append((name, line))
        for a in aisles:
            aisles[a].sort(key=lambda x: x[1].lower())
        return (OrderedDict((a, v) for a, v in aisles.items() if v), sorted(on_hand, key=lambda x: x[1].lower()),
                sorted(staples, key=str.lower))
