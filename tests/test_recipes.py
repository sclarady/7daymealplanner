"""Tests reading ingredient lines and web pages. Does not go online."""
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(HERE))
import core
import lines
import web

FOODS = {i.name for m in core.load_meals(HERE / "meals.txt").values() for i in m.ingredients}


class Lines(unittest.TestCase):
    def test_lines(self):
        for text, want in {
            "1 1/2 cups milk": (1.5, "cup", "milk"),
            "1\u00bd cups whole milk": (1.5, "cup", "milk"),
            "1-1/2 pounds lean ground beef (80/20)": (1.5, "lb", "ground beef"),
            "\u00bd teaspoon kosher salt": (0.5, "tsp", "salt and pepper"),
            "2 to 3 carrots, peeled and sliced": (3, None, "carrot"),
            "2-3 tablespoons olive oil": (3, "tbsp", "oil"),
            "1 (15 ounce) can black beans, drained and rinsed": (1, "can", "black beans"),
            "1 15-oz. can black beans": (1, "can", "black beans"),
            "1 (8 oz) package cream cheese, softened": (1, "pkg", "cream cheese"),
            "4 boneless, skinless chicken breasts": (4, None, "chicken breast"),
            "2 cups shredded cooked chicken": (2, "cup", "cooked chicken"),
            "2 cups shredded sharp cheddar cheese": (2, "cup", "cheddar cheese"),
            "1 large yellow onion, chopped": (1, None, "onion"),
            "3 cloves garlic, minced": (3, "clove", "garlic"),
            "3 garlic cloves": (3, "clove", "garlic"),
            "1 T butter": (1, "tbsp", "butter"),
            "1 t vanilla extract": (1, "tsp", "vanilla"),
            "1 cup plus 2 tablespoons all-purpose flour": (1.125, "cup", "flour"),
            "Salt and freshly ground black pepper, to taste": (None, None, "salt and pepper"),
            "a pinch of salt": (1, "pinch", "salt and pepper"),
            "1 small head cabbage": (1, "head", "cabbage"),
            "500 g ground beef": (500, "g", "ground beef"),
            "Dash pepper": (1, "dash", "salt and pepper"),
            "Heaping \u00bd teaspoon ground cumin": (0.5, "tsp", "cumin"),
            "2 x 400g tins plum tomatoes": (2, "can", "canned tomatoes"),
            "2 (28-oz.) cans crushed tomatoes": (2, "can", "canned tomatoes"),
            "2 carrots, trimmed and finely chopped": (2, None, "carrot"),
            "2 carrots trimmed and finely chopped": (2, None, "carrot"),
            "500g beef mince": (500, "g", "ground beef"),
            "Lettuce, for serving": (None, None, "lettuce"),
            "Can be served with rice": (None, None, None),
            "1/0 cup milk": (None, None, None),
            "2 tablespoons butter or margarine": (2, "tbsp", "butter"),
            "1 can petite diced tomatoes": (1, "can", "diced tomatoes"),
        }.items():
            qty, unit, _, name = lines.read_line(text, FOODS)
            if want[2]:
                self.assertEqual((qty, unit, name), want, text)

    def test_different_foods_stay_different(self):
        for text in ("1 cup almond flour", "1 can coconut milk", "2 green onions", "1 cup heavy cream", "1 cup almond butter",
                     "1 sweet potato", "2 tbsp peanut butter", "1 cup buttermilk"):
            name = lines.read_line(text, FOODS)[3]
            self.assertNotIn(name, ("flour", "milk", "onion", "butter", "potato", "sour cream"), text)

    def test_odd_lines_do_not_crash(self):
        for text in ("", "1", "1/", "()", "((", "1 cup", "\u5869", "- -", "1 (", "3 -", "cup", "a", "1 to"):
            self.assertEqual(len(lines.read_line(text, FOODS)), 4)

    def test_tidy(self):
        self.assertEqual(lines.tidy(" \u2022  2 cups  rice "), "2 cups rice")
        self.assertEqual(lines.tidy_step("2. Stir."), "Stir.")
        self.assertEqual(lines.tidy_step("Step 3: Bake."), "Bake.")
        self.assertEqual(lines.tidy_step("350 degrees is right."), "350 degrees is right.")

    def test_main_items(self):
        f = lambda *l: lines.main_items(l, core.MAINS, 4)
        self.assertEqual(f("1 lb ground beef", "2 slices bacon"), ["hamburger", "bacon"])
        self.assertEqual(f("2 cups chicken broth", "3 potatoes"), ["meatless"])
        self.assertEqual(f("2 eggs", "1 cup flour"), ["meatless"])
        self.assertEqual(f("8 eggs"), ["eggs", "meatless"])
        self.assertEqual(f("1 can chickpeas"), ["beans", "meatless"])
        self.assertEqual(f("2 lb leg of lamb"), [])


def page(data):
    return '<html><head><script>var a = "<b>";</script><script type="application/ld+json">%s</script></head></html>' % (
        data if isinstance(data, str) else json.dumps(data))


FULL = {
    "@type": ["Recipe", "NewsArticle"], "name": "Mom&#39;s Chili", "recipeIngredient": ["1 lb ground beef", " 1 &frac12; cups <b>beans</b> "],
    "recipeInstructions": [{"@type": "HowToSection", "name": "Chili", "itemListElement": [
        {"@type": "HowToStep", "text": "<p>Brown the beef.</p>"}, {"@type": "HowToStep", "text": "2. Simmer."}]}],
    "totalTime": "PT1H15M", "recipeYield": ["6", "6 servings"], "recipeCategory": "Main Course"}


class Pages(unittest.TestCase):
    def test_full_recipe(self):
        for data in (FULL, [FULL], {"@context": "x", "@graph": [{"@type": "WebPage"}, FULL]}):
            self.assertEqual(web.read_recipe(page(data)), {
                "name": "Mom's Chili", "ingredients": ["1 lb ground beef", "1 \u00bd cups beans"],
                "steps": ["Brown the beef.", "Simmer."], "minutes": 75, "serves": 6, "when": ["Dinner"]})

    def test_simple_forms(self):
        r = web.read_recipe(page({"@type": "http://schema.org/Recipe", "name": "Eggs", "recipeIngredient": "2 eggs",
                                  "recipeInstructions": "Crack.<br>Cook.", "prepTime": "PT5M", "cookTime": "PT10M", "recipeYield": 2}))
        self.assertEqual((r["ingredients"], r["steps"], r["minutes"], r["serves"]), (["2 eggs"], ["Crack.", "Cook."], 15, 2))

    def test_serves(self):
        for value, want in ((["24", "24 cookies"], 24), ("24 cookies", 0), ("Serves 4-6", 4), ("4 to 6 servings", 4), (None, 0)):
            self.assertEqual(web.serves_of(value), want, value)

    def test_line_breaks_inside_the_data(self):
        self.assertEqual(web.read_recipe(page('{"@type":"Recipe","name":"A\n B","recipeIngredient":["1 egg"]}'))["name"], "A B")

    def test_no_recipe(self):
        for text in ("", "<html>", page("{oops"), page({"@type": "Recipe", "name": "No food"}), page("[" * 3000),
                     page({"@type": "Recipe", "name": 3, "recipeIngredient": [None, {}], "recipeInstructions": 7})):
            with self.assertRaises(web.RecipeError):
                web.read_recipe(text)

    def test_links(self):
        self.assertEqual(web.clean_link("Look! https://a.com/x?y=1."), "https://a.com/x?y=1")
        self.assertEqual(web.clean_link("www.a.com/chili"), "https://www.a.com/chili")
        for bad in ("", "chili recipe", "file:///etc/passwd", "ftp://a.com/x", "javascript:alert(1)", "http://", "http://[x"):
            self.assertEqual(web.clean_link(bad), "", bad)

    def test_page_problems(self):
        for problem, said in ((urllib.error.HTTPError("u", 404, "", {}, io.BytesIO()), "not found"),
                              (urllib.error.HTTPError("u", 403, "", {}, io.BytesIO()), "would not let"),
                              (urllib.error.URLError("offline"), "internet"), (TimeoutError(), "internet")):
            with mock.patch("urllib.request.urlopen", side_effect=problem), mock.patch("builtins.print"):
                with self.assertRaisesRegex(web.RecipeError, said):
                    web.fetch_page("https://a.com/caf\u00e9")


if __name__ == "__main__":
    unittest.main()
