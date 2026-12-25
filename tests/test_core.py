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

    def recipe(self, **more):
        return dict({"name": "Mom's Chili", "when": ["Dinner"], "minutes": 60, "serves": 8, "link": "https://a.com/x",
                     "ingredients": ["2 lbs lean ground beef", "1 yellow onion, diced", "1 can Rotel", "For the top:",
                                     "feta, for serving", "2 cups water"], "steps": ["Cook it."]}, **more)

    def test_own_recipe(self):
        p = self.p
        p.mains = ["hamburger"]
        self.assertEqual(p.save_recipe(self.recipe()), "Mom's Chili")
        meal = p.meals["Mom's Chili"]
        self.assertIn(meal, p.ideas("Dinner"))
        self.assertNotIn(meal, p.ideas("Lunch"))
        self.assertNotIn("Mom's Chili", MEALS_FILE)
        self.assertEqual(p.favorites, ["Mom's Chili"])
        self.assertEqual(meal.missing(p.have()), ["onion", "rotel", "feta"])
        self.assertEqual(meal.ingredients[0].text(4, meal.serves), "1 lb lean ground beef")
        self.assertEqual(meal.ingredients[0].text(8, meal.serves), "2 lbs lean ground beef")
        # It feeds 8, so for 4 people it is half, and it adds up with a built-in meal.
        p.week["Monday"]["Dinner"], p.week["Tuesday"]["Dinner"] = "Mom's Chili", "Tacos"
        p.mains = []
        aisles, _, staples = p.shopping()
        self.assertIn(("ground beef", "Ground beef (2 lb)"), aisles["Meat and fish"])
        self.assertIn(("feta", "Feta"), aisles["Dairy and eggs"])
        self.assertNotIn("water", staples)
        p.save(), p.save_book()
        q = core.Planner(MEALS_FILE, self.path)
        self.assertEqual((q.week, q.favorites, q.meals["Mom's Chili"].data), (p.week, p.favorites, meal.data))
        q.clear_week()
        q.save()
        self.path.unlink()
        self.assertIn("Mom's Chili", core.Planner(MEALS_FILE, self.path).favorites)

    def test_change_and_delete_recipe(self):
        p = self.p
        p.save_recipe(self.recipe())
        p.week["Monday"]["Dinner"] = "Mom's Chili"
        p.picks = [("Dinner", "Mom's Chili"), ("Dinner", "Tacos")]
        self.assertTrue(p.name_taken("mom's chili") and p.name_taken("tacos"))
        self.assertFalse(p.name_taken("Mom's Chili", "Mom's Chili"))
        p.save_recipe(self.recipe(name="Best Chili", when=["Lunch"]), "Mom's Chili")
        self.assertEqual((p.week["Monday"]["Dinner"], p.favorites, p.picks), ("Best Chili", ["Best Chili"], [("Dinner", "Tacos")]))
        p.save(), p.save_book()
        self.assertEqual(core.Planner(MEALS_FILE, self.path).week, p.week)
        p.delete_recipe("Best Chili")
        self.assertEqual((p.planned(), p.favorites, len(p.meals)), ([], [], len(MEALS_FILE)))
        self.assertNotIn("rotel", p.foods)

    def test_favorites(self):
        p = self.p
        p.set_favorite("Tacos", True)
        p.set_favorite("Tacos", True)
        p.set_favorite("Fluffy Pancakes", True)
        p.save_recipe(self.recipe())
        names = lambda *a, **k: [m.name for m in p.saved_meals(*a, **k)]
        self.assertEqual(names(), ["Fluffy Pancakes", "Mom's Chili", "Tacos"])
        self.assertEqual(names("Breakfast"), ["Fluffy Pancakes"])
        self.assertEqual(names(text="ROTEL"), ["Mom's Chili"])
        p.set_favorite("Mom's Chili", False)
        self.assertEqual((names(text="chili"), names(own=True)), ([], ["Mom's Chili"]))

    def test_own_recipe_left_out(self):
        for food, line in (("seafood", "2 lbs cod"), ("nuts", "1 cup chopped pecans"), ("shellfish", "1 lb crab meat"),
                           ("hamburger", "1 lb ground beef or turkey"), ("mushrooms", "8 oz cremini mushrooms"),
                           ("Fish", "2 anchovies"), ("milk", "1 cup milk")):
            p = core.Planner(MEALS_FILE, self.path)
            p.save_recipe(self.recipe(ingredients=[line]))
            p.week["Monday"]["Dinner"] = "Mom's Chili"
            self.assertFalse(p.is_left_out(p.meals["Mom's Chili"]))
            self.assertTrue(p.add_leave_out(food), food)
            self.assertTrue(p.is_left_out(p.meals["Mom's Chili"]), (food, line))
            self.assertEqual(len(p.week_left_out()), 1)
            self.assertNotIn("Mom's Chili", [m.name for m in p.ideas("Dinner")])

    def test_bad_recipe_files(self):
        self.path.parent.mkdir()
        book = self.path.with_name("recipes.json")
        for bad in ("{oops", "[]", '{"recipes": 4, "favorites": 5}', '{"recipes": [1, {}, {"name": " "}], "favorites": [1, "Gone"]}'):
            book.write_text(bad)
            p = core.Planner(MEALS_FILE, self.path)
            self.assertEqual((len(p.meals), p.favorites), (len(MEALS_FILE), []))
        self.assertTrue(self.path.with_name("recipes.damaged.json").exists())
        book.write_text(json.dumps({"recipes": [{"name": "Tacos", "serves": 0, "minutes": "x", "when": 3, "link": "javascript:x"}]}))
        m = core.Planner(MEALS_FILE, self.path).meals["Tacos (2)"]
        self.assertEqual((m.serves, m.minutes, m.when, m.link, m.time_text), (4, 0, ["Dinner"], "", ""))

    def full_plan(self):
        """A plan with something in every part of it."""
        p = self.p
        p.save_recipe(self.recipe(name="Mom\u2019s Jalape\u00f1o Chili \U0001f336"))
        p.set_favorite("Tacos", True)
        p.week["Monday"]["Dinner"], p.week["Friday"]["Lunch"] = "Mom\u2019s Jalape\u00f1o Chili \U0001f336", "Tacos"
        p.picks, p.mains, p.extras, p.got, p.people = [("Dinner", "Chili")], ["chicken"], ["Rice"], ["onion"], 7
        p.leave_out = ["seafood"]
        p.add_item("Venison", "hamburger")
        p.save(), p.save_book()
        return p

    def files(self):
        return {f.name: f.read_bytes() for f in self.path.parent.iterdir()}

    def test_backup_and_restore(self):
        p = self.full_plan()
        backup = self.path.parent.parent / "my backup.json"
        p.back_up(backup)
        other = core.Planner(MEALS_FILE, self.path.parent.parent / "other computer" / "plan.json")
        other.save_recipe(self.recipe(name="Only Here"))
        kept = other.restore(core.read_backup(backup))
        again = core.Planner(MEALS_FILE, other.path)
        for q in (other, again):
            self.assertEqual((q.plan_data(), q.book_data(), q.foods), (p.plan_data(), p.book_data(), p.foods))
        # What was there before is a backup too, so it can be brought back.
        self.assertEqual(kept.parent, other.path.parent)
        second = other.restore(core.read_backup(kept))
        self.assertEqual((list(other.favorites), other.people, other.planned()), (["Only Here"], 4, []))
        self.assertNotEqual(kept, second)
        self.assertTrue(kept.exists() and second.exists())

    def test_backup_from_windows_or_linux(self):
        p = self.full_plan()
        backup = self.path.parent.parent / "b.json"
        p.back_up(backup)
        text = backup.read_bytes().replace(b"\r\n", b"\n")
        text.decode("ascii")
        want = core.read_backup(backup)
        for other in (text, text.replace(b"\n", b"\r\n"), b"\xef\xbb\xbf" + text):
            backup.write_bytes(other)
            self.assertEqual(core.read_backup(backup), want)

    def test_bad_backups(self):
        p = self.full_plan()
        before = self.files()
        backup = self.path.parent.parent / "b.json"
        p.back_up(backup)
        good = backup.read_bytes()

        def changed(**more):
            return json.dumps(dict(json.loads(good), **more)).encode()
        for bad in (b"", good[:len(good) // 2], b"\xff\xfe\x00", b"[]", b"4", b"[" * 100000, before["plan.json"], before["recipes.json"],
                    changed(app="other"), changed(plan=[]), changed(plan={}), changed(book=None), changed(book={}),
                    changed(book={"favorites": [], "recipes": [{"name": 3}]}), changed(book={"favorites": [4], "recipes": []}),
                    changed(backup="1"), changed(backup=True)):
            backup.write_bytes(bad)
            with self.assertRaises(core.BackupError, msg=bad[:60]):
                core.read_backup(backup)
        backup.write_bytes(changed(backup=core.BACKUP_FORMAT + 1))
        with self.assertRaisesRegex(core.BackupError, "newer version"):
            core.read_backup(backup)
        for path in (backup.with_name("gone.json"), backup.parent):
            with self.assertRaises(core.BackupError):
                core.read_backup(path)
        self.assertEqual(self.files(), before)

    def test_restore_that_cannot_be_saved(self):
        p = self.full_plan()
        backup = self.path.parent.parent / "b.json"
        core.Planner(MEALS_FILE, backup.parent / "empty" / "plan.json").back_up(backup)
        new = core.read_backup(backup)
        plan, book, before = p.plan_data(), p.book_data(), self.files()
        real = core.write_saved
        self.addCleanup(setattr, core, "write_saved", real)
        for broken in ("before-restore", "recipes", "plan"):
            failed = []

            def write(path, data):
                if path.name.startswith(broken) and not failed:
                    failed.append(path)
                    raise OSError("disk full")
                real(path, data)
            core.write_saved = write
            with self.assertRaises(OSError):
                p.restore(new)
            self.assertTrue(failed)
            self.assertEqual((p.plan_data(), p.book_data()), (plan, book), broken)
            now = self.files()
            self.assertEqual({n: now[n] for n in before}, before, broken)

    def test_backup_leaves_other_files_alone(self):
        p = self.full_plan()
        before = self.files()
        for name in ("recipes.json", "plan.json", "mine.json"):
            with self.assertRaises(core.BackupError):
                p.back_up(self.path.with_name(name))
        self.assertEqual(self.files(), before)
        folder = self.path.parent.parent / "usb"
        folder.mkdir()
        (folder / "b.tmp").write_text("mine")
        p.back_up(folder / "b.json")
        self.assertEqual((sorted(f.name for f in folder.iterdir()), (folder / "b.tmp").read_text()), (["b.json", "b.tmp"], "mine"))
        (folder / "taken").mkdir()
        with self.assertRaises(OSError):
            p.back_up(folder / "taken")
        self.assertEqual(sorted(f.name for f in folder.iterdir()), ["b.json", "b.tmp", "taken"])

    def test_aisles(self):
        for name, aisle in (("garlic", "Fruit and vegetables"), ("feta cheese", "Dairy and eggs"), ("tomato paste", core.OTHER_AISLE),
                            ("coconut milk", core.OTHER_AISLE), ("frozen spinach", "Frozen"), ("pork belly", "Meat and fish"),
                            ("egg", "Dairy and eggs"), ("rotel", core.OTHER_AISLE)):
            self.assertEqual(core.aisle_of(name), aisle, name)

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
