"""Clicks through the real window. Pictures of each screen go in the shots folder."""
import faulthandler
import random
import sys
import tempfile
from pathlib import Path

faulthandler.enable()
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QCheckBox, QPushButton

import core
import main

random.seed(4)
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)
app = main.make_app(sys.argv)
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


# Pick by hand and let the app pick, then add to the week.
for text in ("Hamburger", "Chicken", "Rice", "Cheese", "Onions"):
    click(next(c for c in w.chips if c.text() == text))
click(w.pick_buttons["Tacos"])
click(w.auto_button)
assert len(w.p.picks) == 7
shot("1-find")
click(w.add_button)
assert w.stack.currentIndex() == 1 and len(w.p.planned()) == 7
for meal in ("Breakfast", "Lunch"):
    click(w.nav.button(0))
    click(next(b for b in w.segments.buttons() if b.text() == meal))
    click(w.auto_button)
    click(w.add_button)
shot("2-week")

# How many people.
before = w.shop_html()
w.people.setValue(6)
assert w.shop_html() != before
click(w.nav.button(2))
w.findChildren(QCheckBox)[0].click()
assert w.p.got
shot("3-shopping")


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


click(w.nav.button(0))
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

# The printed pages, as a PDF.
printer = QPrinter(QPrinter.HighResolution)
printer.setOutputFormat(QPrinter.PdfFormat)
printer.setOutputFileName(str(SHOTS / "7-printed.pdf"))
main.make_document(w.week_html() + "<div style='page-break-before:always'>%s</div>" % w.shop_html()).print_(printer)
assert (SHOTS / "7-printed.pdf").stat().st_size > 1000

again = core.Planner(meals, saved)
assert (again.week, again.items, again.people) == (w.p.week, w.p.items, 6)
assert not problems, problems
print("OK: every screen works")
