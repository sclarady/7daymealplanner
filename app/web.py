"""Gets a recipe from a web page. Only goes online when the user asks for a link.

Most recipe sites put a plain copy of the recipe in the page for search engines (schema.org "Recipe"). This reads that.
"""
import gzip
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

import online
from lines import tidy, tidy_step

MOST_BYTES = 8 * 1024 * 1024


class RecipeError(Exception):
    """The message is written for the user."""


def clean_link(text):
    """The web address in what was pasted, or ""."""
    found = re.search(r"https?://\S+", text, re.I)
    link = found.group(0) if found else text.strip()
    if not found:
        if not re.match(r"^[\w-]+(\.[\w-]+)+([/?#]\S*)?$", link):
            return ""
        link = "https://" + link
    link = link.rstrip(".,;)>\"'")
    try:
        parts = urllib.parse.urlsplit(link)
        good = parts.scheme.lower() in ("http", "https") and parts.hostname and not parts.username
    except ValueError:
        return ""
    return link if good else ""


def fetch_page(link):
    """The text of a web page."""
    parts = urllib.parse.urlsplit(link)
    address = urllib.parse.urlunsplit((parts.scheme, parts.netloc, urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~"),
                                       urllib.parse.quote(parts.query, safe="/%:@!$&'()*+,;=~?"), ""))
    request = urllib.request.Request(address, headers={
        "User-Agent": "Mozilla/5.0 (compatible; 7DayMealPlanner)", "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.8"})
    try:
        with urllib.request.urlopen(request, timeout=20, context=online.context()) as reply:
            data = reply.read(MOST_BYTES)
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            return data.decode(reply.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as err:
        if err.code in (404, 410):
            raise RecipeError("That page was not found. Check the link and try again.")
        raise RecipeError("That site would not let the program read the page.")
    except Exception as err:        # offline, a wrong address, or an odd answer
        print("Recipe page: %s" % err, file=sys.stderr)
        raise RecipeError("Could not open that page. Check the link and your internet connection.")


class Scripts(HTMLParser):
    """Collects the data blocks in a page."""

    def __init__(self):
        super().__init__()
        self.found, self.inside = [], False

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.inside = "ld+json" in (dict(attrs).get("type") or "").lower()
            if self.inside:
                self.found.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.found[-1] += data


def plain(value):
    """Text without web codes."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if not isinstance(value, str):
        return ""
    text = html.unescape(html.unescape(value))
    return tidy(re.sub(r"</?[a-zA-Z][^<>]*>", " ", text))


def as_list(value):
    return value if isinstance(value, list) else [] if value is None else [value]


def find_recipes(data, depth=0):
    if depth > 12:
        return
    if isinstance(data, list):
        for x in data:
            yield from find_recipes(x, depth + 1)
    elif isinstance(data, dict):
        kinds = [str(t).rsplit("/", 1)[-1].lower() for t in as_list(data.get("@type"))]
        if "recipe" in kinds:
            yield data
        else:
            for x in data.values():
                if isinstance(x, (dict, list)):
                    yield from find_recipes(x, depth + 1)


def split_lines(value):
    """Lines of a text that may use web line breaks."""
    text = re.sub(r"(?i)<\s*(br|/p|/li|/div)\s*/?>", "\n", html.unescape(value))
    return [t for t in (plain(l) for l in text.splitlines()) if t]


def steps_of(value, depth=0):
    out = []
    for x in as_list(value):
        if isinstance(x, str):
            out += split_lines(x)
        elif isinstance(x, dict) and depth < 5:
            if x.get("itemListElement"):
                out += steps_of(x["itemListElement"], depth + 1)
            elif isinstance(x.get("text") or x.get("name"), str):
                out += split_lines(x.get("text") or x["name"])
            elif x.get("item"):
                out += steps_of(x["item"], depth + 1)
        elif isinstance(x, list) and depth < 5:
            out += steps_of(x, depth + 1)
    return [s for s in (tidy_step(s) for s in out) if s]


def minutes_of(value):
    """Minutes in a time such as PT1H30M, or 0."""
    m = re.match(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:[\d.]+S)?)?$", value.strip().upper()) if isinstance(value, str) else None
    return (int(m.group(1) or 0) * 24 + int(m.group(2) or 0)) * 60 + int(m.group(3) or 0) if m else 0


def serves_of(value):
    """How many it feeds, or 0 when the page doesn't say. "24 cookies" is not people."""
    texts = [plain(v) for v in as_list(value)]
    for text in texts:
        m = re.search(r"(\d+)\s*(?:(?:-|\u2013|to)\s*\d+\s*)?(?:servings?|people|persons?|portions?)\b", text, re.I) or \
            re.search(r"(?:serves|servings?|feeds)\D{0,4}(\d+)", text, re.I)
        if m:
            return int(m.group(1))
    return next((int(t) for t in texts if t.isdigit()), 0)


def read_recipe(page):
    """{"name", "ingredients", "steps", "minutes", "serves", "when"} from the text of a page."""
    scripts = Scripts()
    scripts.feed(page)
    scripts.close()
    best = None
    for block in scripts.found:
        try:
            data = json.loads(re.sub(r"^\s*(?:<!--|//<!\[CDATA\[)|(?:-->|//\]\]>)\s*$", "", block), strict=False)
        except (ValueError, RecursionError):
            continue
        for r in find_recipes(data):
            foods = r.get("recipeIngredient") or r.get("ingredients")
            lines = [l for x in as_list(foods) if isinstance(x, str) for l in split_lines(x)]
            recipe = {
                "name": plain((as_list(r.get("name")) or [""])[0]),
                "ingredients": lines, "steps": steps_of(r.get("recipeInstructions")),
                "minutes": minutes_of(r.get("totalTime")) or minutes_of(r.get("prepTime")) + minutes_of(r.get("cookTime")),
                "serves": serves_of(r.get("recipeYield") or r.get("yield")),
            }
            kind = " ".join(plain(c) for c in as_list(r.get("recipeCategory"))).lower()
            recipe["when"] = [m for m, names in (("Breakfast", "breakfast|brunch"), ("Lunch", "lunch|sandwich|salad|soup"),
                                                 ("Dinner", "dinner|supper|main|entree|entr\u00e9e|soup")) if re.search(names, kind)]
            if recipe["name"] and lines and (not best or len(lines) > len(best["ingredients"])):
                best = recipe
    if not best:
        raise RecipeError("There is no recipe on that page that the program can read.")
    return best


def get_recipe(link):
    return read_recipe(fetch_page(link))
