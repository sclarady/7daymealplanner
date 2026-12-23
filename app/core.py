"""Meal data and planning rules. No window code in here."""
import json
import math
import os
import random
import re
from collections import OrderedDict
from pathlib import Path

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

UNITS = {"lb", "oz", "cup", "tbsp", "tsp", "can", "jar", "pkg", "bag", "box", "slice", "head", "stalk", "leaf"}
UNIT_PLURAL = {"cup": "cups", "can": "cans", "jar": "jars", "pkg": "packages", "bag": "bags", "box": "boxes",
               "slice": "slices", "head": "heads", "stalk": "stalks", "leaf": "leaves"}
UNIT_SINGULAR = {"pkg": "package"}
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


def up(n, step):
    """Round up to a step, forgiving tiny arithmetic leftovers."""
    return math.ceil(n / step - 0.001) * step


def near(n):
    """The closest amount a measuring cup or spoon can do."""
    whole = int(n)
    return whole + min([0, 1] + list(FRACTIONS), key=lambda f: abs(f - (n - whole)))


def scaled(qty, unit, people):
    """(amount, unit) of a recipe amount for this many people, in sizes you can really measure or buy."""
    if qty is None or people == WRITTEN_FOR:
        return qty, unit
    qty = qty * people / WRITTEN_FOR
    if unit == "cup" and qty < 0.24:
        qty, unit = qty * 16, "tbsp"
    if unit == "tbsp" and qty < 0.9:
        qty, unit = qty * 3, "tsp"
    if unit in ("cup", "tbsp", "tsp"):
        return max(0.25, near(qty)), unit
    if unit == "lb":
        return up(qty, 0.25), unit
    if unit in ("can", "jar", "pkg", "bag", "box", "head"):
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
    def __init__(self, text):
        m = re.match(r"^(\d*\.?\d+)\s+(.*)$", text.strip())
        self.qty, rest = (float(m.group(1)), m.group(2)) if m else (None, text.strip())
        first, _, tail = rest.partition(" ")
        self.unit = first if m and first in UNITS and tail else None
        self.name = tail if self.unit else rest

    @property
    def staple(self):
        return self.name in STAPLES

    def text(self, people=WRITTEN_FOR):
        qty, unit = scaled(self.qty, self.unit, people)
        return amount_text(qty, unit, self.name)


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
    def __init__(self, name, when, mains, minutes, ingredients, steps):
        self.name, self.when, self.mains, self.minutes = name, when, mains, minutes
        self.ingredients, self.steps = ingredients, steps

    def missing(self, have):
        return [i.name for i in self.ingredients if not i.staple and i.name not in have]

    def uses(self, foods):
        return {i.name for i in self.ingredients} & set(foods)

    @property
    def time_text(self):
        if self.minutes < 90:
            return "%d minutes" % self.minutes
        return "%s hours" % number_text(round(self.minutes / 60 * 2) / 2)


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
        self.meals = meals
        self.path = Path(save_path)
        self.mains, self.extras, self.picks, self.got = [], [], [], []
        self.people = WRITTEN_FOR
        self.leave_out = []     # keys from LEAVE_OUT, or words the user typed
        self.items = []         # the user's own items: {"name": ..., "like": a MAINS or EXTRAS key, or ""}
        self.items_on = []      # names of the ones on hand now
        self.foods = sorted({i.name for m in meals.values() for i in m.ingredients}, key=str.lower)
        self.week = {d: {m: None for m in MEALS} for d in DAYS}
        self.load()

    # saving -----------------------------------------------------------------
    def load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (OSError, ValueError):
            # Keep the damaged file instead of writing over it.
            try:
                self.path.replace(self.path.with_suffix(".damaged.json"))
            except OSError:
                pass
            return
        if not isinstance(data, dict):
            return

        def strings(key):
            value = data.get(key)
            return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
        self.mains = [m for m in strings("mains") if m in MAINS]
        self.extras = [e for e in strings("extras") if e in EXTRAS]
        self.got = strings("got")
        people = data.get("people")
        if type(people) is int and 1 <= people <= MOST_PEOPLE:
            self.people = people
        self.leave_out = [x for x in strings("leave_out") if x in LEAVE_OUT or self.foods_named(x)]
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
                if self._fits(name, m):
                    self.week[d][m] = name

    def _fits(self, name, meal):
        return isinstance(name, str) and name in self.meals and meal in self.meals[name].when

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "mains": self.mains, "extras": self.extras, "picks": self.picks, "got": self.got, "week": self.week,
            "people": self.people, "leave_out": self.leave_out, "items": self.items, "items_on": self.items_on,
        }, indent=1), encoding="utf-8")
        os.replace(str(tmp), str(self.path))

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
        have, out = self.have(), self.foods_left_out()
        mains = set(self.mains) | {i["like"] for i in self.items_in_use() if i["like"] in MAINS}
        found = [m for m in self.meals.values()
                 if when in m.when and (not mains or set(m.mains) & mains) and not m.uses(out)]
        return sorted(found, key=lambda m: (len(m.missing(have)), -len(m.uses(have)), m.minutes, m.name))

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
        out = self.foods_left_out()
        self.mains = [m for m in self.mains if not self.hidden(m)]
        self.extras = [e for e in self.extras if not self.hidden(e)]
        self.picks = [p for p in self.picks if not self.meals[p[1]].uses(out)]

    def hidden(self, key):
        foods = self.covered(key)
        return bool(foods) and set(foods) <= self.foods_left_out()

    def week_left_out(self):
        out = self.foods_left_out()
        return [(d, m, n) for d, m, n in self.planned() if self.meals[n].uses(out)]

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
            for i in self.meals[name].ingredients:
                if i.staple:
                    staples.add(i.name)
                else:
                    units = totals.setdefault(i.name, OrderedDict())
                    units[i.unit] = units.get(i.unit, 0) + (i.qty or 0)
        have = self.have()
        aisles = OrderedDict((a, []) for a in list(AISLES) + [OTHER_AISLE])
        on_hand = []
        for name, units in totals.items():
            parts = []
            for unit, qty in units.items():
                qty = qty * self.people / WRITTEN_FOR
                if unit in ("cup", "tbsp", "tsp"):
                    qty = max(0.25, near(qty))
                else:
                    qty = up(qty, 0.25 if unit == "lb" else 1)
                if unit:
                    word = UNIT_PLURAL.get(unit, unit) if qty > 1 else UNIT_SINGULAR.get(unit, unit)
                    parts.append("%s %s" % (number_text(qty), word))
                else:
                    parts.append(number_text(qty))
            label = list_name(name)
            label = label[0].upper() + label[1:]
            line = "%s (%s)" % (label, " + ".join(parts))
            if name in have:
                for item, _ in self.swaps([name])[:1]:
                    line += ", using your " + item.lower()
                on_hand.append((name, line))
            else:
                aisle = next((a for a, items in AISLES.items() if name in items), OTHER_AISLE)
                aisles[aisle].append((name, line))
        for a in aisles:
            aisles[a].sort(key=lambda x: x[1].lower())
        return (OrderedDict((a, v) for a, v in aisles.items() if v), sorted(on_hand, key=lambda x: x[1].lower()),
                sorted(staples, key=str.lower))
