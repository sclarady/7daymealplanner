"""Clicks through the real window. Pictures of each screen go in the shots folder."""
import copy
import faulthandler
import random
import sys
import tempfile
from pathlib import Path

faulthandler.enable()
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from PyQt5.QtCore import QMimeData, Qt, QTimer
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QCheckBox, QDialogButtonBox, QFileDialog, QLineEdit, QPushButton

import core
import main

random.seed(4)
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)
app = main.make_app(sys.argv)
app.setAttribute(Qt.AA_DontUseNativeDialogs)    # so the test can work the boxes for choosing a file
meals = core.load_meals(ROOT / "app" / "meals.txt")
saved = Path(tempfile.mkdtemp()) / "plan.json"
w = main.Window(core.Planner(meals, saved))
w.setMinimumSize(1080, 620)
w.resize(1240, 740)
w.show()
QTest.qWait(300)
problems = []


def shot(name, widget=None):
    QTest.qWait(150)
    assert (widget or w).grab().save(str(SHOTS / (name + ".png")))


def click(b):
    QTest.mouseClick(b, Qt.LeftButton)
    QTest.qWait(40)


def named(where, text):
    return next(b for b in where.findChildren(QPushButton) if b.text() == text)


def in_dialog(do):
    """Run do(dialog) once the next dialog is open. A failure closes it, so the test cannot hang."""
    def go():
        d = QApplication.activeModalWidget()
        try:
            do(d)
        except Exception as err:
            problems.append(repr(err))
            d.reject()
    QTimer.singleShot(500, go)


# With no meals planned there is nothing to print or copy.
click(w.nav.button(main.SHOP))
assert not named(w, "Print shopping list").isEnabled() and not named(w, "Copy list").isEnabled()
click(w.nav.button(main.FIND))

# Pick by hand and let the app pick, then add to the week.
for text in ("Hamburger", "Chicken", "Rice", "Cheese", "Onions"):
    click(next(c for c in w.chips if c.text() == text))
click(w.pick_buttons["Tacos"])
click(w.auto_button)
assert len(w.p.picks) == 7
shot("1-find")
click(w.add_button)
assert w.stack.currentIndex() == main.WEEK and len(w.p.planned()) == 7
for meal in ("Breakfast", "Lunch"):
    click(w.nav.button(main.FIND))
    click(next(b for b in w.segments.buttons() if b.text() == meal))
    click(w.auto_button)
    click(w.add_button)
shot("2-week")

# How many people.
before = w.shop_html()
w.people.setValue(6)
assert w.shop_html() != before
click(w.nav.button(main.SHOP))
w.findChildren(QCheckBox)[0].click()
assert w.p.got
shot("3-shopping")

# Copy the list, to paste on a phone. What is checked off stays out.
aisles, on_hand, staples = w.p.shopping()
wanted = ["Shopping list", "Feeding 6 people"]
for aisle, items in aisles.items():
    left = ["- " + line for name, line in items if name not in w.p.got]
    if left:
        wanted += ["", aisle] + left
wanted += ["", "You said you have these"] + ["- " + line for _, line in on_hand]
wanted += ["", "Check the cupboard for", ", ".join(staples)]
assert on_hand and staples
QApplication.clipboard().clear()
assert not w.shop_copied.text()
click(named(w, "Copy list"))
assert QApplication.clipboard().text().split("\n") == wanted, QApplication.clipboard().text()
assert w.shop_copied.text().startswith("Copied.")
shot("3-shopping-copied")
click(w.nav.button(main.WEEK))
click(w.nav.button(main.SHOP))
assert not w.shop_copied.text()

# An aisle with everything checked off is left out, and so is the whole list once it is all in the cart.
got = list(w.p.got)
first, items = next(iter(aisles.items()))
w.p.got = [name for name, _ in items]
assert first not in w.shop_text().split("\n")
w.p.got = [name for items in aisles.values() for name, _ in items]
assert w.shop_text().split("\n")[2:5] == ["", "Nothing left to buy.", ""]
w.p.got = got


def recipe(d):
    shot("4-recipe", d)
    d.accept()


in_dialog(recipe)
w.show_recipe("Chicken Fajitas")

# Leave out seafood, with a seafood meal already in the week.
w.p.week["Monday"]["Dinner"] = "Shrimp Tacos"


def leave_out(d):
    d.check_seafood.click()
    d.line.setText("mushrooms")
    click(named(d, "Add"))
    shot("5-leave-out", d)
    in_dialog(lambda ask: click(named(ask, "Take them off")))
    d.accept()


click(w.nav.button(main.FIND))
in_dialog(leave_out)
click(w.leave_button)
assert w.p.leave_out == ["seafood", "mushrooms"], (w.p.leave_out, problems)
assert w.p.week["Monday"]["Dinner"] is None
assert "Shrimp" not in [c.text() for c in w.chips]


def own_item(d):
    d.line.setText("venison")
    d.like.setCurrentText("Hamburger")
    click(named(d, "Add"))
    shot("6-own-items", d)
    d.accept()


in_dialog(own_item)
click(named(w, "Add your own item"))
assert w.p.items == [{"name": "Venison", "like": "hamburger"}], problems

# A new version. The answers are made up, so this does not go online.
def answer(latest):
    def fetch():
        if not latest:
            raise OSError("offline")
        return latest
    w.updates.fetch = fetch


assert not w.update_bar.isVisible()
answer("99.0")
w.updates.look()
QTest.qWait(300)
assert w.update_bar.isVisible() and "99.0 is available" in w.update_text.text()
shot("8-new-version")
click(named(w, "Skip this version"))
assert not w.update_bar.isVisible()


def about(d):
    said = []
    for latest in ("99.0", main.VERSION, None):
        answer(latest)
        click(d.check)
        QTest.qWait(300)
        said.append((d.status.text().split(".")[0], d.get.isVisible()))
        if latest == "99.0":
            shot("9-about", d)
    assert said == [("Version 99", True), ("You have the newest version", False),
                    ("Could not check for a new version", False)], said
    d.tell.click()
    d.accept()


in_dialog(about)
click(named(w, "About"))
assert not w.updates.on, problems

# Favorites. The web page is made up, so this does not go online.
click(w.nav.button(main.FAVORITES))
assert "No favorites yet" in w.saved_found.text()
click(w.nav.button(main.FIND))
click(next(b for b in w.segments.buttons() if b.text() == "Dinner"))


def heart(where, name):
    return next(b for b in where.findChildren(main.HeartButton) if b.meal == name and b.isVisibleTo(where))


click(heart(w, "Tacos"))
assert w.p.favorites == ["Tacos"] and heart(w, "Tacos").isChecked()
PAGE = {"name": "Mac & Cheese <b>Bake</b>", "ingredients": ["1 lb elbow macaroni", "2 1/2 cups shredded cheddar cheese",
        "3 cups whole milk", "4 tablespoons butter", "1/2 teaspoon smoked paprika", "2 cloves garlic, minced"],
        "steps": ["Boil the macaroni.", "Mix it all and bake 25 minutes."], "minutes": 50, "serves": 8, "when": []}


def web_link(d):
    d.line.setText("nonsense")
    click(d.get)
    assert "does not look like a link" in d.message.text()

    def refuse(link):
        raise main.RecipeError("That site does not let programs read its pages.", "mac" in link)
    main.get_recipe = refuse
    d.line.setText("https://example.com/")
    click(d.get)
    QTest.qWait(200)
    assert d.write.isVisible() and not d.copy_steps.isVisible()
    d.line.setText("https://example.com/mac")
    click(d.get)
    QTest.qWait(200)
    assert "does not let" in d.message.text() and d.write.isVisible() and d.copy_steps.isVisible()
    shot("10-from-the-web", d)
    opened = []
    main.QDesktopServices.openUrl = lambda url: opened.append(url.toString())
    click(d.open_page)
    assert opened == ["https://example.com/mac"]
    QApplication.clipboard().setText("Nothing to cook here")
    click(d.use)
    assert "No recipe was found" in d.message.text() and d.isVisible() and d.copy_steps.isVisible()
    main.get_recipe = lambda link: dict(PAGE)
    in_dialog(check_recipe)
    click(d.get)


def check_recipe(d):
    assert d.serves.value() == 8 and d.link.text() == "https://example.com/mac"
    shot("11-check-recipe", d)
    d.name.setText("tacos")
    click(d.save_button)
    assert "already a meal" in d.message.text()
    d.name.setText(PAGE["name"])
    click(d.save_button)


def copy_page(d):
    d.line.setText("https://example.com/mac")
    click(d.get)
    QTest.qWait(200)
    page = QMimeData()
    page.setText("Mac Bake\nServings:\n6\nIngredients\n1 lb macaroni\n2 cups milk\nDirections\nBoil.\nBake.\nNutrition Facts\n9")
    page.setHtml("<h1>Mac Bake</h1>")
    QApplication.clipboard().setMimeData(page)
    in_dialog(check_copied)
    click(d.use)


def check_copied(d):
    data = d.typed()
    assert (data["name"], data["serves"], data["link"]) == ("Mac Bake", 6, "https://example.com/mac"), data
    assert data["ingredients"] == ["1 lb macaroni", "2 cups milk"] and data["steps"] == ["Boil.", "Bake."], data
    d.reject()


def refuse_all(link):
    raise main.RecipeError("That site does not let programs read its pages.", True)


click(w.nav.button(main.FAVORITES))
main.get_recipe = refuse_all
in_dialog(copy_page)
click(named(w, "Add from the web"))
QTest.qWait(700)
assert not problems, problems
in_dialog(web_link)
click(named(w, "Add from the web"))
QTest.qWait(700)
assert not problems, problems
MAC = PAGE["name"]
assert w.p.favorites == ["Tacos", MAC] and set(w.saved_buttons) == {"Tacos", MAC}


def write_own(d):
    click(d.save_button)
    assert "a name" in d.message.text()
    d.name.setText("Grandma's Pot Roast")
    d.ingredients.setPlainText("3 lb chuck roast\n4 carrots, peeled\n\nFor the gravy:\n1/4 cup flour")
    d.steps.setPlainText("1. Brown the roast.\n2. Cook it low for 8 hours.")
    d.when["Lunch"].setChecked(True)
    shot("12-write-my-own", d)
    click(d.save_button)


in_dialog(write_own)
click(named(w, "Write my own"))
ROAST = "Grandma's Pot Roast"
assert not problems and w.p.meals[ROAST].when == ["Lunch", "Dinner"], problems
assert w.p.meals[ROAST].mains == ["beef"]
shot("13-favorites")
w.search.setText("carrots")
assert set(w.saved_buttons) == {ROAST}
w.search.clear()
click(w.saved_choices["Mine"])
assert set(w.saved_buttons) == {MAC, ROAST}
click(w.saved_choices["Dinner"])

# Onto the week: an open day, a day that is taken, a pick, and one spot at a time.
w.p.week["Monday"]["Dinner"] = None
w.add_to_day(MAC, "Monday", "Dinner")
taken = w.p.week["Tuesday"]["Dinner"]
in_dialog(lambda ask: click(named(ask, "Keep it")))
w.add_to_day(MAC, "Tuesday", "Dinner")
assert (w.p.week["Monday"]["Dinner"], w.p.week["Tuesday"]["Dinner"]) == (MAC, taken)
in_dialog(lambda ask: click(named(ask, "Replace it")))
w.add_to_day(MAC, "Tuesday", "Dinner")
assert w.p.week["Tuesday"]["Dinner"] == MAC


def from_menu(text, part=None):
    """Choose from the next menu that opens."""
    def go():
        menu = QApplication.activePopupWidget()
        try:
            if part:
                menu = next(a.menu() for a in menu.actions() if a.text() == part)
            action = next(a for a in menu.actions() if a.text().startswith(text))
            top = QApplication.activePopupWidget()
            if part:
                top.setActiveAction(menu.menuAction())
                QTest.qWait(300)
            menu.setActiveAction(action)
            QTest.keyClick(menu, Qt.Key_Return)
        except Exception as err:
            problems.append(repr(err))
            QApplication.activePopupWidget().close()
    QTimer.singleShot(300, go)


w.p.week["Wednesday"]["Lunch"] = w.p.week["Wednesday"]["Dinner"] = None
from_menu("Wednesday lunch: open", "Lunch")
click(next(b for b in w.saved_grid.findChildren(QPushButton) if b.accessibleName() == "Add %s to a day" % ROAST))
QTest.qWait(100)
assert w.p.week["Wednesday"]["Lunch"] == ROAST, problems
from_menu("Wednesday dinner: open")
click(next(b for b in w.saved_grid.findChildren(QPushButton) if b.accessibleName() == "Add %s to a day" % MAC))
QTest.qWait(100)
assert w.p.week["Wednesday"]["Dinner"] == MAC and MAC + " is on Wednesday dinner" in w.saved_found.text(), problems
w.p.week["Wednesday"]["Lunch"] = None
w.p.picks = []
click(w.saved_choices["All"])
from_menu("For lunch")
click(w.saved_buttons[ROAST])
assert w.p.picks == [("Lunch", ROAST)], problems
click(w.saved_buttons[ROAST])
click(w.saved_choices["Dinner"])
click(w.saved_buttons[ROAST])
assert w.p.picks == [("Dinner", ROAST)] and w.saved_buttons[ROAST].text() == "Picked"
click(w.saved_buttons[ROAST])
assert w.p.picks == []
w.choose_for("Friday", "Lunch")
click(w.nav.button(main.FAVORITES))
assert w.banner.isVisible() and not w.tray.isVisible() and ROAST in w.saved_buttons and MAC not in w.saved_buttons
shot("14-favorites-for-a-day")
click(w.saved_buttons[ROAST])
assert w.p.week["Friday"]["Lunch"] == ROAST and w.stack.currentIndex() == main.WEEK and not w.banner.isVisible()
assert "&lt;b&gt;" in w.recipe_html(MAC) and "&lt;b&gt;" in w.week_html()


def own_recipe(d):
    shot("15-own-recipe", d)
    in_dialog(change)
    click(named(d, "Change"))


def change(d):
    d.name.setText("Sunday Roast")
    click(d.save_button)


in_dialog(own_recipe)
w.show_recipe(ROAST)
assert w.p.week["Friday"]["Lunch"] == "Sunday Roast" and "Sunday Roast" in w.p.favorites, problems


def delete(d):
    in_dialog(lambda ask: click(named(ask, "Delete it")))
    click(named(d, "Delete"))


in_dialog(delete)
w.show_recipe("Sunday Roast")
assert w.p.week["Friday"]["Lunch"] is None and "Sunday Roast" not in w.p.meals, problems


def leave_unsaved(d):
    d.name.setText("Half written")
    in_dialog(lambda ask: click(named(ask, "Keep writing")))
    d.reject()
    assert d.isVisible()
    in_dialog(lambda ask: click(named(ask, "Close it")))
    d.reject()


click(w.nav.button(main.FAVORITES))
click(w.saved_choices["All"])
in_dialog(leave_unsaved)
click(named(w, "Write my own"))
assert not w.p.name_taken("Half written")
click(heart(w.saved_grid, "Tacos"))
assert w.p.favorites == [MAC] and set(w.saved_buttons) == {MAC}

# Back up, change everything, and restore.
backup = Path(tempfile.mkdtemp()) / "my meals.json"
junk = backup.with_name("junk.json")
junk.write_text("not a backup")
said = []


def choose_file(name, then):
    """Type a file name in the next box for choosing a file. then(dialog) handles the box that comes after it."""
    def go(d):
        assert isinstance(d, QFileDialog), d
        said.append(d.selectedFiles())
        d.findChild(QLineEdit).setText(str(name))
        in_dialog(then)
        click(d.findChild(QDialogButtonBox).buttons()[0])
    return go


def message(d):
    said.append(d.text())
    d.accept()


def from_about(text, name, then, picture=None):
    """Open About and click Back up or Restore."""
    said.clear()

    def go(d):
        if picture:
            shot(picture, d)
        in_dialog(choose_file(name, then))
        click(named(d, text))
        assert QApplication.activeModalWidget() is d
        d.accept()
    in_dialog(go)
    click(named(w, "About"))
    assert not problems, problems


def restore(answer):
    def go(d):
        said.append(d.text())
        shot("18-restore", d)
        if answer == "Replace it":
            in_dialog(message)
        click(named(d, answer))
    return go


def everything():
    return copy.deepcopy((w.p.plan_data(), w.p.book_data()))


from_about("Back up", backup.with_suffix(""), message, "17-about")     # the .json is added
assert backup.exists() and main.QDir.toNativeSeparators(str(backup)) in said[-1], said
assert said[0][0].endswith(".json") and "7 Day Meal Planner" in said[0][0], said
saved_then = everything()
w.p.clear_week()
w.p.delete_recipe(MAC)
w.people.setValue(2)
w.p.leave_out = []
w.p.remove_item("Venison")
w.refresh_choices()
w.save(True)
changed = everything()
from_about("Restore", junk, message)
assert "not a backup" in said[-1] and "Nothing was changed" in said[-1] and everything() == changed, said
from_about("Restore", backup, restore("Keep what I have"))
assert everything() == changed and not list(saved.parent.glob("before-restore*"))
w.choose_for("Monday", "Lunch")
from_about("Restore", backup, restore("Replace it"))
kept = list(saved.parent.glob("before-restore*"))
assert everything() == saved_then != changed and len(kept) == 1 and str(kept[0]) in said[-1], said
assert w.people.value() == 6 and "people" == w.people_word.text() and not w.target and not w.banner.isVisible()
assert "Venison" in [c.text() for c in w.chips] and w.leave_button.text().endswith("(2)") and w.tray.isVisible()
for page in (main.FAVORITES, main.WEEK, main.SHOP):
    click(w.nav.button(page))
    from_about("Restore", kept[0], restore("Replace it"))
    from_about("Restore", backup, restore("Replace it"))
    assert w.stack.currentIndex() == page and everything() == saved_then
click(w.nav.button(main.FAVORITES))
assert set(w.saved_buttons) == {MAC}

# Everything still fits in the smallest window.
w.resize(1080, 620)
shot("16-smallest")
assert w.width() == 1080, w.width()
w.resize(1240, 740)

# The printed pages, as a PDF.
printer = QPrinter(QPrinter.HighResolution)
printer.setOutputFormat(QPrinter.PdfFormat)
printer.setOutputFileName(str(SHOTS / "7-printed.pdf"))
main.make_document(w.week_html() + "<div style='page-break-before:always'>%s</div>" % w.shop_html()).print_(printer)
assert (SHOTS / "7-printed.pdf").stat().st_size > 1000

again = core.Planner(meals, saved)
assert (again.week, again.items, again.people) == (w.p.week, w.p.items, 6)
assert again.favorites == [MAC] and again.meals[MAC].link == "https://example.com/mac"
assert not problems, problems
print("OK: every screen works")
