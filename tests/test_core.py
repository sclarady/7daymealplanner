import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(HERE))
import core
from core import DAYS, MAINS, MEALS, MEATS

MEALS_FILE = core.load_meals(HERE / "meals.txt")


class Data(unittest.TestCase):
    def test_mains_match_ingredients(self):
        for m in MEALS_FILE.values():
            names = {i.name for i in m.ingredients}
            for k in m.mains:
                if k != "meatless":
                    self.assertTrue(names & set(MAINS[k][1]), (m.name, k))
            if "meatless" in m.mains:
                self.assertFalse(names & {i for k in MEATS for i in MAINS[k][1]}, m.name)

    def test_every_covered_ingredient_is_used(self):
        used = {i.name for m in MEALS_FILE.values() for i in m.ingredients}
        for group in [v[1] for v in MAINS.values()] + list(core.EXTRAS.values()):
            for i in group:
                self.assertIn(i, used)

    def test_enough_ideas(self):
        for k in MAINS:
            for when, least in (("Breakfast", 2), ("Lunch", 3), ("Dinner", 6)):
                n = sum(k in m.mains and when in m.when for m in MEALS_FILE.values())
                self.assertGreaterEqual(n, least, (k, when))

    def test_pieces_are_named_in_the_plural(self):
        counted = {i.name for m in MEALS_FILE.values() for i in m.ingredients if i.qty and not i.unit}
        self.assertEqual(counted, core.PIECES)

    def test_raw_poultry_has_a_temperature(self):
        for m in MEALS_FILE.values():
            if {i.name for i in m.ingredients} & {"chicken breast", "chicken thigh", "chicken drumstick", "turkey breast"}:
                self.assertIn("165", " ".join(m.steps), m.name)


class Plan(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "sub" / "plan.json"
        self.p = core.Planner(MEALS_FILE, self.path)

    def test_ideas_match_choice(self):
        self.p.mains = ["chicken"]
        for m in self.p.ideas("Dinner"):
            self.assertIn("chicken", m.mains)
            self.assertIn("Dinner", m.when)

    def test_on_hand_comes_first(self):
        self.p.mains = ["hamburger"]
        self.p.extras = ["Pasta", "Broth", "Milk", "Cheese"]
        self.assertEqual(self.p.ideas("Dinner")[0].name, "One-Pan Cheeseburger Macaroni")

    def test_limit_seven(self):
        self.assertEqual(self.p.pick_for_me("Dinner", 7), 7)
        self.assertEqual(len({n for _, n in self.p.picks}), 7)
        spare = next(m.name for m in self.p.ideas("Dinner") if ("Dinner", m.name) not in self.p.picks)
        self.assertFalse(self.p.toggle_pick("Dinner", spare))
        self.assertTrue(self.p.toggle_pick(*self.p.picks[0]))
        self.assertEqual(len(self.p.picks), 6)

    def test_week_fills_open_days_only(self):
        self.p.week["Thursday"]["Dinner"] = "Chili"
        self.p.pick_for_me("Dinner", 7, random.Random(1))
        first = self.p.picks[0][1]
        self.assertEqual(self.p.add_picks_to_week("Wednesday"), (6, 1))
        self.assertEqual(self.p.week["Wednesday"]["Dinner"], first)
        self.assertEqual(self.p.week["Thursday"]["Dinner"], "Chili")
        self.assertEqual(len(self.p.picks), 1)

    def test_shopping_adds_up(self):
        self.p.week["Monday"]["Dinner"] = "Tacos"
        self.p.week["Tuesday"]["Dinner"] = "Chili"
        self.p.extras = ["Onions"]
        aisles, on_hand, staples = self.p.shopping()
        self.assertIn(("ground beef", "Ground beef (2 lb)"), aisles["Meat and fish"])
        self.assertEqual([n for n, _ in on_hand], ["onion"])
        self.assertIn("chili powder", staples)

    def test_save_and_reload(self):
        self.p.mains = ["pork"]
        self.p.pick_for_me("Lunch", 3)
        self.p.week["Friday"]["Dinner"] = "Tacos"
        self.p.save()
        q = core.Planner(MEALS_FILE, self.path)
        self.assertEqual((q.mains, q.picks, q.week), (self.p.mains, self.p.picks, self.p.week))

    def test_bad_save_files(self):
        self.path.parent.mkdir()
        for bad in ["{oops", "[]", '{"mains": 3, "week": [], "picks": [1]}',
                    json.dumps({"week": {"Monday": {"Dinner": "Gone Meal", "Lunch": 4}}, "picks": [["Dinner", "Fluffy Pancakes"]]})]:
            self.path.write_text(bad)
            q = core.Planner(MEALS_FILE, self.path)
            self.assertEqual((q.planned(), q.picks), ([], []))

    def test_swap(self):
        self.p.week["Monday"]["Dinner"] = "Chili"
        self.assertTrue(self.p.swap("Monday", "Dinner"))
        self.assertNotEqual(self.p.week["Monday"]["Dinner"], "Chili")

    def test_leave_out_seafood(self):
        sea = set(MAINS["fish"][1] + MAINS["shrimp"][1])
        self.p.mains = ["fish", "chicken"]
        self.p.week["Monday"]["Dinner"] = "Shrimp Tacos"
        self.p.picks = [("Dinner", "Fish Tacos"), ("Dinner", "Tacos")]
        self.assertTrue(self.p.add_leave_out("Seafood"))
        self.assertEqual((self.p.leave_out, self.p.mains, self.p.picks), (["seafood"], ["chicken"], [("Dinner", "Tacos")]))
        self.p.mains = []
        for when in MEALS:
            self.assertTrue(self.p.ideas(when))
            for m in self.p.ideas(when):
                self.assertFalse(m.uses(sea), m.name)
        self.assertEqual(self.p.week_left_out(), [("Monday", "Dinner", "Shrimp Tacos")])
        self.p.save()
        self.assertEqual(core.Planner(MEALS_FILE, self.path).leave_out, ["seafood"])

    def test_leave_out_words(self):
        f = self.p.foods_named
        self.assertEqual(f("Mushrooms"), ["cream of mushroom soup", "mushrooms"])
        self.assertEqual(f("peppers"), ["bell pepper"])
        self.assertEqual(f("tomatoes")[0:1], ["diced tomatoes"])
        self.assertIn("cheddar cheese", f("cheese"))
        self.assertIn("tuna", f("fish"))
        self.assertEqual((f("anchovies"), f("  "), f("!!")), ([], [], []))
        self.assertFalse(self.p.add_leave_out("anchovies"))

    def test_own_items(self):
        self.p.add_item("venison", "hamburger")
        self.assertTrue(all("hamburger" in m.mains for m in self.p.ideas("Dinner")))
        self.assertEqual(self.p.swaps(["ground beef", "onion"]), [("venison", "ground beef")])
        self.p.week["Monday"]["Dinner"] = "Tacos"
        self.assertIn(("ground beef", "Ground beef (1 lb), using your venison"), self.p.shopping()[1])
        self.p.add_item("Spinach")
        self.assertIn("spinach", self.p.have())
        self.p.add_item("beef")
        self.assertNotIn("beef broth", self.p.have())
        self.p.save()
        q = core.Planner(MEALS_FILE, self.path)
        self.assertEqual((q.items, q.items_on), (self.p.items, self.p.items_on))
        self.p.remove_item("Venison")
        self.assertEqual([i["name"] for i in self.p.items], ["Spinach", "beef"])
        self.p.items_on = []
        self.assertEqual(self.p.have(), set())

    def test_people(self):
        t = lambda s, n: core.Ingredient(s).text(n)
        self.assertEqual(t("1.5 lb ground beef", 2), "3/4 lb ground beef")
        self.assertEqual(t("1.5 lb ground beef", 6), "2 1/4 lb ground beef")
        self.assertEqual(t("1 egg", 2), "1 egg")
        self.assertEqual(t("8 egg", 3), "6 eggs")
        self.assertEqual(t("1 can tomato sauce", 6), "1 1/2 cans tomato sauce")
        self.assertEqual(t(".33 cup soy sauce", 12), "1 cup soy sauce")
        self.assertEqual(t(".25 cup flour", 2), "2 tbsp flour")
        self.assertEqual(t("1 tbsp cornstarch", 1), "3/4 tsp cornstarch")
        self.assertEqual(t("butter", 9), "butter")
        for m in MEALS_FILE.values():
            for i in m.ingredients:
                self.assertEqual(i.text(4), i.text())
                for n in range(1, core.MOST_PEOPLE + 1):
                    text = i.text(n)
                    self.assertFalse(text.startswith("0"), (text, n))
                    if i.qty:
                        q, u = core.scaled(i.qty, i.unit, n)
                        size = {"cup": 48, "tbsp": 3, "tsp": 1}
                        ratio = (q * size.get(u, 1)) / (i.qty * size.get(i.unit, 1) * n / 4)
                        self.assertGreater(ratio, 0.75, (m.name, text, n))
        self.p.week["Monday"]["Dinner"] = "Tacos"
        self.p.people = 6
        self.assertIn(("ground beef", "Ground beef (1 1/2 lb)"), self.p.shopping()[0]["Meat and fish"])
        self.p.save()
        self.assertEqual(core.Planner(MEALS_FILE, self.path).people, 6)
        for bad in ("0", "99", '"5"', "true", "null"):
            self.path.write_text('{"people": %s}' % bad)
            self.assertEqual(core.Planner(MEALS_FILE, self.path).people, 4)

    def test_amounts(self):
        t = lambda s: core.Ingredient(s).text()
        self.assertEqual(t("8 egg"), "8 eggs")
        self.assertEqual(t(".5 lb ground beef"), "1/2 lb ground beef")
        self.assertEqual(t("1.5 cup milk"), "1 1/2 cups milk")
        self.assertEqual(t("4 potato"), "4 potatoes")
        self.assertEqual(t("butter"), "butter")
        self.assertEqual(t(".5 head lettuce"), "1/2 head lettuce")


if __name__ == "__main__":
    unittest.main()
