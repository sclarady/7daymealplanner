#!/usr/bin/env python3
"""7 Day Meal Planner - the window."""
import html
import os
import sys
import threading
from datetime import date
from pathlib import Path

from PyQt5.QtCore import QDir, QStandardPaths, Qt, QTimer, QUrl, pyqtSignal
from PyQt5.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPainterPath, QPalette, QPen, QTextDocument
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QCompleter, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QStackedWidget, QTextBrowser,
    QVBoxLayout, QWidget)

from core import (
    DAYS, EXTRAS, LEAVE_OUT, LONGEST_NAME, MAINS, MAX_PICKS, MEALS, MOST_MINUTES, MOST_PEOPLE, MOST_SERVED, WRITTEN_FOR,
    BackupError, Planner, list_name, load_meals, read_backup, words)
import update_now
from updates import PAGE as DOWNLOAD_PAGE, Updates
from web import RecipeError, clean_link, get_recipe, read_copied

APP_NAME = "7 Day Meal Planner"
VERSION = "1.5.2"
HERE = Path(__file__).resolve().parent
INK, SOFT, PINE, LINE, PAGE = "#1E2B26", "#55655D", "#1F5C4A", "#CBD8D0", "#EDF3EF"
# Breakfast is yolk, lunch is greens, dinner is plum, everywhere in the app.
TINT = {"Breakfast": ("#FBE7B4", "#8A5A00"), "Lunch": ("#D5EACF", "#2F6B2C"), "Dinner": ("#EBD8E8", "#6B2F63")}
HEART = "#C2334D"
FIND, FAVORITES, WEEK, SHOP = range(4)      # the pages, in order

STYLE = """
* { font-size: 15px; color: %(INK)s; }
QMainWindow, QDialog, QMessageBox, #page { background: %(PAGE)s; }
QScrollArea, #clear { background: transparent; border: none; }
#top { background: %(PINE)s; }
#brand { color: white; font-size: 20px; font-weight: 700; }
#ontop { color: white; font-weight: 600; }
#nav { background: transparent; color: white; border: none; border-radius: 8px; padding: 10px 18px; font-weight: 600; }
#nav:hover { background: #2C7460; }
#nav:checked { background: white; color: %(PINE)s; }
#nav:focus { border: 2px solid #E9A820; }
#side, #tray, #panel, #card { background: white; border: 1px solid %(LINE)s; border-radius: 12px; }
#side { border-radius: 0; border-top: none; border-bottom: none; border-left: none; }
#tray { border-radius: 0; border-left: none; border-right: none; border-bottom: none; }
#h1 { font-size: 24px; font-weight: 700; }
#h2 { font-size: 17px; font-weight: 700; }
#soft { color: %(SOFT)s; }
#cardname { font-size: 17px; font-weight: 700; }
QPushButton { background: white; border: 1px solid #A9BBB0; border-radius: 8px; padding: 8px 14px; }
QPushButton:hover { background: #E3EDE7; }
QPushButton:focus { border: 2px solid %(PINE)s; padding: 7px 13px; }
QPushButton:disabled { color: #8B9891; background: #F2F5F3; border-color: #D8E0DB; }
#go { background: %(PINE)s; color: white; border: 1px solid %(PINE)s; font-weight: 700; }
#go:hover { background: #2C7460; }
#go:disabled { background: #B8C7BF; border-color: #B8C7BF; color: white; }
#go:focus { border: 2px solid #E9A820; }
#chip { padding: 9px 8px; text-align: left; }
#chip:checked { background: %(PINE)s; color: white; border-color: %(PINE)s; font-weight: 600; }
#chip:checked:focus { border: 2px solid #E9A820; padding: 8px 7px; }
#pick:checked { background: %(PINE)s; color: white; border-color: %(PINE)s; font-weight: 700; }
#link { border: none; background: transparent; color: %(PINE)s; text-decoration: underline; padding: 4px; }
#slot { border: 2px dashed #B4C4BB; background: transparent; border-radius: 10px; padding: 4px; }
#open { border: 1px dashed #A9BBB0; background: transparent; border-radius: 10px; }
#open QLabel { color: %(SOFT)s; }
#banner { background: #FBE7B4; border-radius: 10px; }
QMenu { background: white; border: 1px solid %(LINE)s; padding: 4px; }
QMenu::item { padding: 8px 22px; }
QMenu::item:selected { background: %(PINE)s; color: white; }
QTextBrowser { background: white; border: 1px solid %(LINE)s; border-radius: 10px; padding: 10px; }
QLineEdit { background: white; border: 1px solid #A9BBB0; border-radius: 8px; padding: 8px; }
QLineEdit:focus { border: 2px solid %(PINE)s; padding: 7px; }
QPlainTextEdit { background: white; border: 1px solid #A9BBB0; border-radius: 8px; padding: 4px; }
QPlainTextEdit:focus { border: 2px solid %(PINE)s; padding: 3px; }
#heart { border: 1px solid transparent; background: transparent; padding: 0; }
#heart:hover { background: #F8E9EC; }
#heart:focus { border: 2px solid %(PINE)s; }
#segAll, #segMine { font-size: 16px; font-weight: 700; padding: 10px 14px; }
#segAll:checked, #segMine:checked { background: %(PINE)s; color: white; border-color: %(PINE)s; }
#warn { color: #8A3A00; font-weight: 600; }
QCheckBox { spacing: 10px; padding: 5px; }
QToolTip { background: white; color: %(INK)s; border: 1px solid %(LINE)s; }
""" % globals()
for _m, (_bg, _fg) in TINT.items():
    STYLE += """
    #full%(m)s { background: %(bg)s; border: 1px solid %(fg)s; border-radius: 10px; }
    #full%(m)s:hover { border: 2px solid %(fg)s; }
    #full%(m)s QLabel { color: %(fg)s; font-weight: 700; }
    #tag%(m)s { background: %(bg)s; color: %(fg)s; font-weight: 700; border-radius: 8px; padding: 8px; }
    #seg%(m)s { font-size: 16px; font-weight: 700; padding: 10px 14px; }
    #seg%(m)s:checked { background: %(fg)s; color: white; border-color: %(fg)s; }
    """ % {"m": _m, "bg": _bg, "fg": _fg}


def label(text="", name="", wrap=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    w.setWordWrap(wrap)
    return w


def button(text, click, name="", checkable=False):
    b = QPushButton(text)
    b.setObjectName(name)
    b.setCheckable(checkable)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda *_: click())
    return b


def frame(name, layout_type=QVBoxLayout, margins=(0, 0, 0, 0), gap=8):
    f = QFrame()
    f.setObjectName(name)
    box = layout_type(f)
    box.setContentsMargins(*margins)
    box.setSpacing(gap)
    return f, box


def scroller(inner):
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    s.setWidget(inner)
    s.viewport().setAutoFillBackground(False)
    return s


def empty(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            empty(item.layout())


class WrapButton(QPushButton):
    """A button whose words wrap onto more lines."""

    def __init__(self, text, name, click, height):
        super().__init__()
        self.setObjectName(name)
        self.setMinimumHeight(height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(text)
        box = QVBoxLayout(self)
        box.setContentsMargins(8, 4, 8, 4)
        words = label(text, "", True)
        words.setAlignment(Qt.AlignCenter)
        words.setAttribute(Qt.WA_TransparentForMouseEvents)
        box.addWidget(words)
        self.clicked.connect(lambda *_: click(self))


class HeartButton(QPushButton):
    """A heart that is filled in for a favorite. Drawn here, so it looks the same with any font."""

    def __init__(self, name, on, click):
        super().__init__()
        self.meal = name
        self.setObjectName("heart")
        self.setCheckable(True)
        self.setFixedSize(36, 36)
        self.setCursor(Qt.PointingHandCursor)
        self.toggled.connect(self.describe)
        self.setChecked(on)
        self.describe(on)
        self.clicked.connect(lambda on: click(name, on))

    def describe(self, on):
        self.setToolTip("Take out of favorites" if on else "Save to favorites")
        self.setAccessibleName(("Take %s out of favorites" if on else "Save %s to favorites") % self.meal)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2 + 1)
        shape = QPainterPath()
        shape.moveTo(0, 8)
        shape.cubicTo(-14, -1, -9, -11, 0, -5)
        shape.cubicTo(9, -11, 14, -1, 0, 8)
        p.setPen(QPen(QColor(HEART if self.isChecked() else SOFT), 1.8))
        p.setBrush(QColor(HEART) if self.isChecked() else Qt.NoBrush)
        p.drawPath(shape)


class CardGrid(QWidget):
    """Cards in as many columns as fit."""

    def __init__(self):
        super().__init__()
        self.setObjectName("clear")
        self.cards, self.columns = [], 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 12, 12)
        self.grid.setSpacing(12)

    def show_cards(self, cards):
        empty(self.grid)
        self.cards = cards
        self.place()

    def place(self):
        self.columns = max(1, self.width() // 270)
        for c in range(12):
            self.grid.setColumnStretch(c, 1 if c < self.columns else 0)
        for r in range(self.grid.rowCount()):
            self.grid.setRowStretch(r, 0)
        for i, card in enumerate(self.cards):
            self.grid.addWidget(card, i // self.columns, i % self.columns)
        self.grid.setRowStretch(len(self.cards) // self.columns + 1, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if max(1, self.width() // 270) != self.columns:
            self.place()


class ListDialog(QDialog):
    """A box to type a food in, with the foods already added below it."""

    def __init__(self, planner, parent, title, note):
        super().__init__(parent)
        self.p = planner
        self.setWindowTitle(title)
        self.setMinimumWidth(540)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(20, 18, 20, 18)
        self.box.setSpacing(10)
        self.box.addWidget(label(title, "h1"))
        self.box.addWidget(label(note, "soft", True))

    def add_typing(self, hint):
        row = QHBoxLayout()
        self.line = QLineEdit()
        self.line.setPlaceholderText(hint)
        self.line.setAccessibleName(hint)
        self.line.setMaxLength(30)
        done = QCompleter([list_name(f) for f in self.p.foods], self.line)
        done.setCaseSensitivity(Qt.CaseInsensitive)
        done.setFilterMode(Qt.MatchContains)
        self.line.setCompleter(done)
        self.line.returnPressed.connect(self.add)
        row.addWidget(self.line, 1)
        add = button("Add", self.add)
        add.setAutoDefault(False)
        row.addWidget(add)
        self.box.addLayout(row)

    def typed(self):
        """What was typed, finished off when only one food starts that way ("spin" is spinach)."""
        text = " ".join(self.line.text().split())
        starts = [list_name(f) for f in self.p.foods if f.lower().startswith(text.lower())]
        return starts[0] if len(starts) == 1 and len(text) > 2 and not self.p.foods_named(text) else text

    def add_ending(self):
        self.message = label("", "", True)
        self.box.addWidget(self.message)
        inner = QWidget()
        inner.setObjectName("clear")
        self.rows = QVBoxLayout(inner)
        self.rows.setContentsMargins(0, 0, 8, 0)
        self.rows.setSpacing(4)
        self.list = scroller(inner)
        self.list.setMinimumHeight(130)
        self.box.addWidget(self.list, 1)

    def add_done(self):
        row = QHBoxLayout()
        row.addStretch()
        done = button("Done", self.accept, "go")
        done.setAutoDefault(False)
        row.addWidget(done)
        self.box.addLayout(row)

    def show_rows(self, rows):
        empty(self.rows)
        for text, remove in rows:
            f, row = frame("panel", QHBoxLayout, (12, 4, 6, 4))
            row.addWidget(label(text, "", True), 1)
            b = button("Remove", lambda remove=remove: QTimer.singleShot(0, remove), "link")
            b.setAutoDefault(False)
            b.setAccessibleName("Remove " + text)
            row.addWidget(b)
            self.rows.addWidget(f)
        self.rows.addStretch()
        self.list.setVisible(bool(rows))


class LeaveOutDialog(ListDialog):
    def __init__(self, planner, parent):
        super().__init__(planner, parent, "Foods to leave out",
                         "Meals with these will not show up in the ideas.")
        g = QGridLayout()
        for i, (key, (text, _)) in enumerate(LEAVE_OUT.items()):
            c = QCheckBox(text)
            c.setChecked(key in self.p.leave_out)
            c.toggled.connect(lambda on, key=key: self.toggle(key, on))
            setattr(self, "check_" + key, c)
            g.addWidget(c, i // 2, i % 2)
        self.box.addLayout(g)
        self.add_typing("Type another food, like mushrooms")
        self.add_ending()
        self.box.addWidget(label("This goes by the ingredient names, so check labels too if it is for an allergy.",
                                 "soft", True))
        self.add_done()
        self.refresh()

    def toggle(self, key, on):
        if on and key not in self.p.leave_out:
            self.p.leave_out.append(key)
        elif not on and key in self.p.leave_out:
            self.p.leave_out.remove(key)
        self.p.drop_left_out()
        self.refresh()

    def add(self):
        text = self.typed()
        if not text:
            return
        if not self.p.add_leave_out(text):
            self.message.setText('None of the meals use "%s", so there is nothing to leave out.' % text)
            return
        for key in LEAVE_OUT:
            getattr(self, "check_" + key).setChecked(key in self.p.leave_out)
        # The list of suggestions fills the box in after Enter, so clear it once that is over.
        QTimer.singleShot(0, self.line.clear)
        self.refresh()

    def remove(self, word):
        self.p.leave_out.remove(word)
        self.refresh()

    def refresh(self):
        self.show_rows([(w[0].upper() + w[1:], lambda w=w: self.remove(w))
                        for w in self.p.leave_out if w not in LEAVE_OUT])
        gone = sum(self.p.is_left_out(m) for m in self.p.meals.values())
        self.message.setText("%d of %d meals are still in the ideas." % (len(self.p.meals) - gone, len(self.p.meals)))


class ItemsDialog(ListDialog):
    def __init__(self, planner, parent):
        super().__init__(planner, parent, "Your own items",
                         "Add food you have that is not on the list. If the recipes do not use it by name, pick what "
                         "it can take the place of. Venison can be used like hamburger, for example.")
        self.add_typing("Type an item, like venison or spinach")
        row = QHBoxLayout()
        row.addWidget(label("Use it like"))
        self.like = QComboBox()
        self.like.setMinimumHeight(38)
        self.like.addItem("Just itself", "")
        for k, v in MAINS.items():
            if v[1] and not self.p.hidden(k):
                self.like.addItem(v[0], k)
        for k in EXTRAS:
            if not self.p.hidden(k):
                self.like.addItem(k, k)
        row.addWidget(self.like, 1)
        self.box.addLayout(row)
        self.add_ending()
        self.add_done()
        self.refresh()

    def add(self):
        name = self.typed()
        if not name:
            return
        like = self.like.currentData()
        same = next((t for t in [v[0] for v in MAINS.values()] + list(EXTRAS) if words(t) == words(name)), None)
        if same:
            self.message.setText("%s is already on the list on the left." % same)
            return
        if not like and not self.p.foods_ending(name):
            self.message.setText('No recipe uses "%s" by name. Pick what it can take the place of, then click Add.' % name)
            self.like.setFocus()
            return
        self.p.add_item(name[0].upper() + name[1:], like)
        self.like.setCurrentIndex(0)
        QTimer.singleShot(0, self.line.clear)
        self.message.setText("%s added." % (name[0].upper() + name[1:]))
        self.refresh()

    def remove(self, name):
        self.p.remove_item(name)
        self.message.setText("%s removed." % name)
        self.refresh()

    def refresh(self):
        rows = []
        for i in self.p.items:
            text = i["name"]
            if i["like"]:
                text += " (used like %s)" % (MAINS[i["like"]][0] if i["like"] in MAINS else i["like"]).lower()
            rows.append((text, lambda n=i["name"]: self.remove(n)))
        self.show_rows(rows)


def tell(parent, text):
    """A message that shows names from recipes as they are, whatever is in them."""
    box = QMessageBox(QMessageBox.Information, APP_NAME, "", QMessageBox.Ok, parent)
    box.setTextFormat(Qt.PlainText)
    box.setText(text)
    box.setTextInteractionFlags(Qt.TextSelectableByMouse)      # so the name of a file can be copied
    box.exec_()


def choose_file(parent, title, name=""):
    """Ask where to save a file, or which one to open when there is no name. Returns "" if the person cancels."""
    d = QFileDialog(parent, title)
    folder = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
    d.setDirectory(folder if os.path.isdir(folder) else str(Path.home()))
    d.setNameFilters(["Backups (*.json)", "All files (*)"])
    if name:
        d.setAcceptMode(QFileDialog.AcceptSave)
        d.setDefaultSuffix("json")
        d.selectFile(name)
    else:
        d.setFileMode(QFileDialog.ExistingFile)
    chosen = d.selectedFiles()[0] if d.exec_() == QDialog.Accepted else ""
    d.deleteLater()
    return chosen


def sure(parent, text, yes, no):
    box = QMessageBox(QMessageBox.Question, APP_NAME, "", parent=parent)
    box.setTextFormat(Qt.PlainText)
    box.setText(text)
    go = box.addButton(yes, QMessageBox.AcceptRole)
    stay = box.addButton(no, QMessageBox.RejectRole)
    box.setDefaultButton(stay)
    box.setEscapeButton(stay)
    box.exec_()
    return box.clickedButton() is go


class RecipeDialog(QDialog):
    """The form for a person's own recipe. What they typed is in self.answer after Save."""

    def __init__(self, planner, parent, title, data=None, old=None, note=""):
        super().__init__(parent)
        self.p, self.old, self.answer = planner, old, None
        data = data or {}
        self.setWindowTitle(title)
        room = QApplication.primaryScreen().availableGeometry()
        self.resize(min(860, room.width() - 40), min(680, room.height() - 60))
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(10)
        box.addWidget(label(title, "h1"))
        if note:
            box.addWidget(label(note, "soft", True))
        self.name = QLineEdit(data.get("name", ""))
        self.name.setMaxLength(LONGEST_NAME)
        self.name.setPlaceholderText("Name of the meal")
        self.name.setAccessibleName("Name of the meal")
        self.name.setCursorPosition(0)
        box.addWidget(self.name)
        row = QHBoxLayout()
        row.addWidget(label("Good for"))
        self.when = {}
        for m in MEALS:
            c = QCheckBox(m)
            c.setChecked(m in (data.get("when") or ["Dinner"]))
            self.when[m] = c
            row.addWidget(c)
        row.addStretch()
        row.addWidget(label("Feeds"))
        self.serves = self.number(1, MOST_SERVED, data.get("serves") or WRITTEN_FOR, "How many people the recipe feeds")
        row.addWidget(self.serves)
        row.addSpacing(10)
        row.addWidget(label("Minutes"))
        self.minutes = self.number(0, MOST_MINUTES, data.get("minutes") or 0, "Minutes to make it")
        self.minutes.setSpecialValueText("Not sure")
        self.minutes.setSingleStep(5)
        self.minutes.setMinimumWidth(110)
        row.addWidget(self.minutes)
        box.addLayout(row)
        sides = QHBoxLayout()
        sides.setSpacing(12)
        self.ingredients = self.writing(sides, "Ingredients, one on each line", data.get("ingredients"),
                                        "1 1/2 cups milk\n2 lb ground beef\n1 onion, chopped")
        self.steps = self.writing(sides, "Steps, one on each line", data.get("steps"),
                                  "Brown the beef and drain it.\nAdd the onion and cook until soft.")
        box.addLayout(sides, 1)
        self.link = QLineEdit(data.get("link", ""))
        self.link.setPlaceholderText("Link to the web page, if there is one")
        self.link.setAccessibleName("Link to the web page")
        self.link.setCursorPosition(0)
        box.addWidget(self.link)
        self.message = label("", "warn", True)
        self.message.hide()
        box.addWidget(self.message)
        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel", self.reject)
        cancel.setAutoDefault(False)
        row.addWidget(cancel)
        self.save_button = button("Save recipe", self.save, "go")
        self.save_button.setAutoDefault(False)
        row.addWidget(self.save_button)
        box.addLayout(row)
        self.before = self.typed()

    def number(self, least, most, value, about):
        n = QSpinBox()
        n.setRange(least, most)
        n.setValue(value)
        n.setMinimumSize(76, 38)
        n.setAccessibleName(about)
        return n

    def writing(self, sides, title, lines, hint):
        box = QVBoxLayout()
        box.addWidget(label(title, "h2"))
        t = QPlainTextEdit("\n".join(lines or []))
        t.setPlaceholderText(hint)
        t.setAccessibleName(title)
        t.setTabChangesFocus(True)
        box.addWidget(t)
        sides.addLayout(box, 1)
        return t

    def typed(self):
        return {"name": " ".join(self.name.text().split()), "when": [m for m in MEALS if self.when[m].isChecked()],
                "serves": self.serves.value(), "minutes": self.minutes.value(),
                "ingredients": [l.strip() for l in self.ingredients.toPlainText().splitlines() if l.strip()],
                "steps": [l.strip() for l in self.steps.toPlainText().splitlines() if l.strip()],
                "link": self.link.text().strip()}

    def stop(self, text, where):
        self.message.setText(text)
        self.message.show()
        where.setFocus()

    def save(self):
        data = self.typed()
        if not data["name"]:
            return self.stop("Give the meal a name.", self.name)
        if self.p.name_taken(data["name"], self.old):
            return self.stop('There is already a meal called "%s". Change the name a little.' % data["name"], self.name)
        if not data["when"]:
            return self.stop("Pick breakfast, lunch or dinner. You can pick more than one.", self.when["Dinner"])
        if data["link"]:
            data["link"] = clean_link(data["link"])
            if not data["link"]:
                return self.stop("That link does not look right. Fix it or leave it empty.", self.link)
        self.answer = data
        self.accept()

    def reject(self):
        if self.typed() == self.before or sure(self, "Close without saving this recipe?", "Close it", "Keep writing"):
            super().reject()


class LinkDialog(QDialog):
    """Asks for a link and gets the recipe from that page."""
    came = pyqtSignal(object, object)   # the recipe or None, and the RecipeError if it went wrong

    def __init__(self, parent):
        super().__init__(parent)
        self.recipe, self.write_it = None, False
        self.setWindowTitle("Add from the web")
        self.setMinimumWidth(580)
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(10)
        box.addWidget(label("Add from the web", "h1"))
        box.addWidget(label("Copy the link of a recipe page and paste it here. You can check the recipe and change it "
                            "before it is saved.", "soft", True))
        self.line = QLineEdit()
        self.line.setPlaceholderText("Paste the link here")
        self.line.setAccessibleName("Link to the recipe page")
        copied = clean_link(QApplication.clipboard().text().strip()[:2000]) if "://" in QApplication.clipboard().text() else ""
        self.line.setText(copied)
        self.line.selectAll()
        self.line.returnPressed.connect(self.look)
        box.addWidget(self.line)
        self.message = label("", "", True)
        box.addWidget(self.message)
        self.copy_steps = QWidget()
        copy = QVBoxLayout(self.copy_steps)
        copy.setContentsMargins(0, 0, 0, 0)
        copy.setSpacing(10)
        copy.addWidget(label("You can still get it by copying the page yourself:", "h2", True))
        for step in ("1. Click Open the page.",
                     "2. On the page, hold Ctrl and press A, then hold Ctrl and press C. That copies all of it.",
                     "3. Come back here and click Use what I copied."):
            copy.addWidget(label(step, "", True))
        row = QHBoxLayout()
        self.open_page = button("Open the page", lambda: QDesktopServices.openUrl(QUrl(self.link)))
        self.use = button("Use what I copied", self.use_copied, "go")
        for b in (self.open_page, self.use):
            b.setAutoDefault(False)
            row.addWidget(b)
        row.addStretch()
        copy.addLayout(row)
        self.copy_steps.hide()
        box.addWidget(self.copy_steps)
        row = QHBoxLayout()
        self.write = button("Write it in myself", self.write_in)
        self.write.hide()
        row.addWidget(self.write)
        row.addStretch()
        cancel = button("Cancel", self.reject)
        self.get = button("Get recipe", self.look, "go")
        for b in (self.write, cancel, self.get):
            b.setAutoDefault(False)
        row.addWidget(cancel)
        row.addWidget(self.get)
        box.addLayout(row)
        self.came.connect(self.finish)

    def look(self):
        if not self.get.isEnabled():
            return
        self.link = clean_link(self.line.text())
        if not self.link:
            self.message.setText("That does not look like a link. It should start with https://")
            return
        self.get.setEnabled(False)
        self.line.setEnabled(False)
        self.write.hide()
        self.copy_steps.hide()
        self.message.setText("Getting the recipe...")
        threading.Thread(target=self.work, args=(self.link,), daemon=True).start()

    def work(self, link):
        try:
            answer = (get_recipe(link), None)
        except RecipeError as err:
            answer = (None, err)
        except Exception as err:
            print("Recipe page: %r" % err, file=sys.stderr)
            answer = (None, RecipeError("The recipe on that page could not be read.", True))
        try:
            self.came.emit(*answer)
        except RuntimeError:
            pass                        # closed meanwhile

    def finish(self, recipe, problem):
        if recipe:
            self.recipe = dict(recipe, link=self.link)
            self.accept()
            return
        self.get.setEnabled(True)
        self.line.setEnabled(True)
        self.message.setText(str(problem))
        self.copy_steps.setVisible(problem.can_copy)
        self.write.show()
        self.layout().activate()
        self.adjustSize()               # make room for the steps

    def use_copied(self):
        copied = QApplication.clipboard().mimeData()
        try:
            self.recipe = dict(read_copied(copied.text(), copied.html(), self.link), link=self.link)
        except RecipeError as err:
            self.message.setText("%s Make sure you copied the whole page, then try again." % err)
            return
        self.accept()

    def write_in(self):
        self.recipe, self.write_it = {"link": self.link}, True
        self.accept()


class AboutDialog(QDialog):
    """The version, the choices for hearing about new ones, and backups."""

    def __init__(self, updates, parent, back_up, restore):
        super().__init__(parent)
        self.updates = updates
        self.setWindowTitle("About")
        self.setMinimumWidth(480)
        box = QVBoxLayout(self)
        box.setContentsMargins(20, 18, 20, 18)
        box.setSpacing(10)
        box.addWidget(label(APP_NAME, "h1"))
        box.addWidget(label("Version %s. Made by Shawn M. Clarady." % VERSION, "soft"))
        self.tell = QCheckBox("Tell me about new versions")
        self.tell.setChecked(updates.on)
        self.tell.toggled.connect(updates.set_on)
        box.addWidget(self.tell)
        box.addWidget(label("Checks GitHub once a day while the program is open. Nothing about you or your meals is sent.",
                            "soft", True))
        self.status = label("", "", True)
        box.addWidget(self.status)
        row = QHBoxLayout()
        self.check = button("Check now", self.look)
        self.get = button(update_now.label(), lambda: get_update(self), "go")
        row.addWidget(self.check)
        row.addWidget(self.get)
        row.addStretch()
        box.addLayout(row)
        box.addSpacing(10)
        box.addWidget(label("Back up your meals", "h2"))
        box.addWidget(label("Saves your plan, favorites and own recipes in one file. Use it to keep a spare copy or to "
                            "move to another computer.", "soft", True))
        row = QHBoxLayout()
        save = button("Back up", lambda: back_up(self))
        bring = button("Restore", lambda: restore(self))
        close = button("Close", self.accept)
        for b in (self.check, self.get, save, bring, close):
            b.setAutoDefault(False)
        row.addWidget(save)
        row.addWidget(bring)
        row.addStretch()
        row.addWidget(close)
        box.addLayout(row)
        updates.checked.connect(self.answer)
        self.show_newer(updates.known())

    def show_newer(self, version):
        self.get.setVisible(bool(version))
        self.status.setText("Version %s is available." % version if version else "")

    def look(self):
        self.check.setEnabled(False)
        self.status.setText("Checking...")
        self.updates.look(True)

    def answer(self, version, asked, worked):
        self.check.setEnabled(True)
        self.show_newer(self.updates.known())
        if not worked:
            self.status.setText("Could not check for a new version. Check your internet connection and try again.")
        elif not self.updates.known():
            self.status.setText("You have the newest version.")


def get_update(parent):
    """Installs the new version, or opens its page where that can't be done from here (Windows)."""
    if update_now.can_install():
        update_now.run(parent, VERSION)
    else:
        QDesktopServices.openUrl(QUrl(DOWNLOAD_PAGE))


class Window(QWidget):
    def __init__(self, planner):
        super().__init__()
        self.p = planner
        self.updates = Updates(VERSION, os.path.join(os.path.dirname(str(planner.path)), "updates.json"), self)
        self.updates.checked.connect(self.show_update)
        self.when = "Dinner"
        self.target = None      # (day, meal) while choosing for one spot in the week
        self.pick_buttons = {}
        self.saved_buttons = {}     # the same, on the Favorites page
        self.saved_kind = "All"     # which button is on there: All, a meal, or Mine
        self.save_warned = False
        self.setObjectName("page")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(APP_NAME)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.build_top())
        root.addWidget(self.build_update_bar())
        root.addWidget(self.build_banner())
        self.stack = QStackedWidget()
        for page in (self.build_find(), self.build_favorites(), self.build_week(), self.build_shop()):
            self.stack.addWidget(page)
        root.addWidget(self.stack, 1)
        root.addWidget(self.build_tray())
        self.refresh_ideas()
        self.refresh_tray()
        self.go_to(0)

    # frame -------------------------------------------------------------------
    def build_top(self):
        top, row = frame("top", QHBoxLayout, (20, 10, 20, 10), 6)
        row.addWidget(label(APP_NAME, "brand"))
        row.addSpacing(24)
        self.nav = QButtonGroup(self)
        for i, text in enumerate(("Find meals", "Favorites", "My week", "Shopping list")):
            b = button(text, lambda i=i: self.go_to(i), "nav", True)
            self.nav.addButton(b, i)
            row.addWidget(b)
        row.addStretch()
        row.addWidget(label("Feeding", "ontop"))
        self.people = QSpinBox()
        self.people.setRange(1, MOST_PEOPLE)
        self.people.setValue(self.p.people)
        self.people.setMinimumSize(76, 38)
        self.people.setAccessibleName("How many people to feed")
        self.people.setToolTip("Recipe amounts and the shopping list change to match")
        self.people.valueChanged.connect(self.set_people)
        row.addWidget(self.people)
        self.people_word = label("", "ontop")
        self.people_word.setMinimumWidth(60)
        row.addWidget(self.people_word)
        self.people_word.setText(self.people_text().split()[1])
        row.addWidget(button("About", self.show_about, "nav"))
        return top

    # new versions --------------------------------------------------------------
    def build_update_bar(self):
        self.update_bar, box = frame("clear", QHBoxLayout, (20, 12, 20, 12))
        inside, row = frame("banner", QHBoxLayout, (14, 8, 8, 8))
        self.update_text = label("", "h2")
        row.addWidget(self.update_text, 1)
        row.addWidget(button("Skip this version", self.skip_update))
        row.addWidget(button(update_now.label(), lambda: get_update(self), "go"))
        box.addWidget(inside)
        self.update_bar.hide()
        return self.update_bar

    def show_update(self, version, asked, worked):
        if worked:
            self.update_version = version
            self.update_text.setText("%s %s is available. You have %s." % (APP_NAME, version, VERSION))
            self.update_bar.setVisible(bool(version))

    def skip_update(self):
        self.updates.skip(self.update_version)
        self.update_bar.hide()

    def show_about(self):
        d = AboutDialog(self.updates, self, self.back_up, self.restore)
        d.exec_()
        self.updates.checked.disconnect(d.answer)
        d.deleteLater()
        if not self.updates.on:
            self.update_bar.hide()

    # backups -------------------------------------------------------------------
    def back_up(self, parent):
        path = choose_file(parent, "Back up", "%s %s.json" % (APP_NAME, date.today().isoformat()))
        if not path:
            return
        try:
            self.p.back_up(path)
        except BackupError as err:
            tell(parent, str(err))
        except OSError as err:
            tell(parent, "The backup could not be saved there. Try another folder.\n\n%s" % err)
        else:
            tell(parent, "Your plan, favorites and recipes are backed up in:\n\n%s" % QDir.toNativeSeparators(path))

    def restore(self, parent):
        path = choose_file(parent, "Restore")
        if not path:
            return
        try:
            data = read_backup(path)
        except BackupError as err:
            tell(parent, "%s Nothing was changed." % err)
            return
        if not sure(parent, 'Replace your plan, favorites and recipes with the ones in "%s"?\n\nA copy of what you have '
                    "now will be kept." % os.path.basename(path), "Replace it", "Keep what I have"):
            return
        try:
            kept = self.p.restore(data)
        except OSError as err:
            tell(parent, "The backup could not be restored, so your plan is still the way it was.\n\n%s" % err)
            return
        self.show_restored()
        tell(parent, "Your backup is restored.\n\nWhat you had before is in this file. To go back to it, restore it the "
             "same way:\n\n%s" % QDir.toNativeSeparators(str(kept)))

    def show_restored(self):
        if self.target:
            self.stop_target()
        self.people.blockSignals(True)
        self.people.setValue(self.p.people)
        self.people.blockSignals(False)
        self.people_word.setText(self.people_text().split()[1])
        self.fill_side()
        self.refresh_ideas()
        self.refresh_tray()
        self.go_to(self.stack.currentIndex())

    def people_text(self):
        return "1 person" if self.p.people == 1 else "%d people" % self.p.people

    def set_people(self, n):
        self.p.people = n
        self.people_word.setText(self.people_text().split()[1])
        self.save()
        if self.stack.currentIndex() == SHOP:
            self.refresh_shop()

    def go_to(self, i):
        if i not in (FIND, FAVORITES) and self.target:
            self.stop_target()
        self.nav.button(i).setChecked(True)
        if i == FAVORITES:
            self.refresh_favorites()
        elif i == WEEK:
            self.refresh_week()
        elif i == SHOP:
            self.refresh_shop()
        self.stack.setCurrentIndex(i)
        self.tray.setVisible(i in (FIND, FAVORITES) and not self.target)

    def save(self, book=False):
        """Save the plan, and the favorites and recipes too when they changed."""
        try:
            if book:
                self.p.save_book()
            self.p.save()
        except OSError as err:
            if not self.save_warned:
                self.save_warned = True
                QMessageBox.warning(self, APP_NAME, "Your plan could not be saved, so it will be lost when you "
                                    "close the program.\n\n%s" % err)

    # find meals ----------------------------------------------------------------
    def build_find(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        middle = QHBoxLayout()
        middle.setSpacing(0)
        middle.addWidget(self.build_side())

        right = QVBoxLayout()
        right.setContentsMargins(20, 16, 8, 0)
        right.setSpacing(12)
        row = QHBoxLayout()
        self.segments = QButtonGroup(self)
        for m in MEALS:
            b = button(m, lambda m=m: self.set_when(m), "seg" + m, True)
            b.setChecked(m == self.when)
            self.segments.addButton(b)
            row.addWidget(b)
        row.addStretch()
        self.auto, arow = frame("clear", QHBoxLayout)
        arow.addWidget(label("Choose for me:"))
        self.count = QSpinBox()
        self.count.setRange(1, MAX_PICKS)
        self.count.setValue(MAX_PICKS)
        self.count.setMinimumSize(76, 40)
        self.count.setAccessibleName("How many meals")
        arow.addWidget(self.count)
        self.auto_button = button("Pick meals", self.pick_for_me, "go")
        arow.addWidget(self.auto_button)
        row.addWidget(self.auto)
        right.addLayout(row)
        self.found = label("", "h2", True)
        frow = QHBoxLayout()
        frow.addWidget(self.found, 1)
        self.leave_button = button("", self.edit_leave_out)
        frow.addWidget(self.leave_button)
        right.addLayout(frow)
        self.grid = CardGrid()
        self.idea_scroll = scroller(self.grid)
        right.addWidget(self.idea_scroll, 1)
        middle.addLayout(right, 1)
        outer.addLayout(middle, 1)
        return page

    def build_banner(self):
        self.banner, box = frame("clear", QHBoxLayout, (20, 12, 20, 0))
        inside, row = frame("banner", QHBoxLayout, (14, 8, 8, 8))
        self.banner_text = label("", "h2")
        row.addWidget(self.banner_text, 1)
        row.addWidget(button("Cancel", lambda: self.go_to(WEEK)))
        box.addWidget(inside)
        self.banner.hide()
        return self.banner

    def build_side(self):
        side, sbox = frame("side")
        self.side_scroll = scroller(QWidget())
        sbox.addWidget(self.side_scroll)
        side.setFixedWidth(330)
        self.fill_side()
        return side

    def fill_side(self):
        """Build the choices again after foods are left out or items are added."""
        at = self.side_scroll.verticalScrollBar().value()
        inner, box = frame("clear", QVBoxLayout, (16, 16, 12, 16), 8)
        self.chips = []

        def group(title, note, names):
            box.addWidget(label(title, "h2"))
            box.addWidget(label(note, "soft", True))
            g = QGridLayout()
            g.setSpacing(6)
            for i, (chosen, key, text) in enumerate(names):
                b = button(text, lambda c=chosen, k=key: self.toggle_have(c, k), "chip", True)
                b.setChecked(key in chosen)
                b.setToolTip(text)
                b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                g.addWidget(b, i // 2, i % 2)
                g.setColumnStretch(i % 2, 1)
                self.chips.append(b)
            box.addLayout(g)
            box.addSpacing(10)
        p = self.p
        mine = [(p.items_on, i["name"], i["name"], i["like"] in MAINS) for i in p.items if not p.hidden(i["like"])]
        group("What do you have?", "Pick one or more for the main part of the meal.",
              [(p.mains, k, v[0]) for k, v in MAINS.items() if not p.hidden(k)] + [x[:3] for x in mine if x[3]])
        group("Anything else on hand?", "Meals you can already make move to the top.",
              [(p.extras, k, k) for k in EXTRAS if not p.hidden(k)] + [x[:3] for x in mine if not x[3]])
        box.addWidget(button("Add your own item", self.edit_items, "go"))
        box.addWidget(button("Clear all of these", self.clear_have))
        box.addStretch()
        self.side_scroll.setWidget(inner)
        inner.show()
        QTimer.singleShot(0, lambda: self.side_scroll.verticalScrollBar().setValue(at))

    def refresh_choices(self):
        self.save()
        self.fill_side()
        self.refresh_ideas()
        self.refresh_tray()

    def edit_leave_out(self):
        d = LeaveOutDialog(self.p, self)
        d.exec_()
        d.deleteLater()
        self.refresh_choices()
        planned = self.p.week_left_out()
        if planned:
            if sure(self, "These meals in your week use something you left out:\n\n%s"
                    % "\n".join("%s %s: %s" % (d, m.lower(), n) for d, m, n in planned), "Take them off", "Keep them"):
                for day, meal, _ in planned:
                    self.p.week[day][meal] = None
                self.save()

    def edit_items(self):
        d = ItemsDialog(self.p, self)
        d.exec_()
        d.deleteLater()
        self.refresh_choices()

    def build_tray(self):
        tray, box = frame("tray", QHBoxLayout, (16, 10, 16, 10), 10)
        self.tray = tray
        left = QVBoxLayout()
        self.tray_title = label("", "h2")
        left.addWidget(self.tray_title)
        self.slots = QHBoxLayout()
        self.slots.setSpacing(6)
        left.addLayout(self.slots)
        box.addLayout(left, 1)
        right = QVBoxLayout()
        row = QHBoxLayout()
        row.addWidget(label("Start on"))
        self.start = QComboBox()
        self.start.addItems(DAYS)
        self.start.setCurrentIndex(date.today().isoweekday() % 7)
        self.start.setMinimumHeight(38)
        row.addWidget(self.start)
        right.addLayout(row)
        self.add_button = button("Add to my week", self.add_to_week, "go")
        right.addWidget(self.add_button)
        box.addLayout(right)
        return tray

    def set_when(self, meal):
        self.when = meal
        self.refresh_ideas()

    def toggle_have(self, chosen, key):
        if key in chosen:
            chosen.remove(key)
        else:
            chosen.append(key)
        self.save()
        self.refresh_ideas()

    def clear_have(self):
        self.p.mains.clear()
        self.p.extras.clear()
        self.p.items_on.clear()
        for c in self.chips:
            c.setChecked(False)
        self.save()
        self.refresh_ideas()

    def mains_text(self):
        names = [MAINS[m][0].lower() for m in MAINS if m in self.p.mains]
        names += [i["name"].lower() for i in self.p.items_in_use() if i["like"] in MAINS]
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1] if names else ""

    def refresh_ideas(self):
        have, ideas = self.p.have(), self.p.ideas(self.when)
        kind = self.when.lower()
        n = len(self.p.leave_out)
        self.leave_button.setText("Foods to leave out" + (" (%d)" % n if n else ""))
        if self.mains_text():
            self.found.setText("%d %s %s: %s" % (len(ideas), kind, "idea" if len(ideas) == 1 else "ideas",
                                                 self.mains_text()))
        else:
            self.found.setText("All %d %s ideas. Pick what you have on the left to narrow them down." % (len(ideas), kind))
        self.pick_buttons = {}
        self.grid.show_cards([self.card(m, have) for m in ideas])
        self.idea_scroll.verticalScrollBar().setValue(0)
        self.sync_picks()

    def card(self, meal, have, saved=False):
        f, box = frame("card", QVBoxLayout, (14, 12, 14, 12), 6)
        row = QHBoxLayout()
        row.addWidget(label(meal.name, "cardname", True), 1)
        row.addWidget(HeartButton(meal.name, meal.name in self.p.favorites, self.set_favorite), 0, Qt.AlignTop)
        box.addLayout(row)
        about = [meal.time_text] if meal.time_text else []
        if saved:
            about.append(" or ".join(meal.when).lower())
        if meal.own:
            about.append("your recipe")
        text = ", ".join(about)
        box.addWidget(label(text[:1].upper() + text[1:], "soft", True))
        if saved and self.p.is_left_out(meal):
            box.addWidget(label("Has a food you leave out", "warn", True))
        need = [list_name(n) for n in meal.missing(have)]
        if not meal.ingredients:
            text = "No ingredients written down"
        elif not need:
            text = "You have what you need"
        else:
            text = "Also needs: " + ", ".join(need[:5]) + (" and %d more" % (len(need) - 5) if len(need) > 5 else "")
        box.addWidget(label(text, "", True))
        box.addStretch()
        row = QHBoxLayout()
        row.addWidget(button("Recipe", lambda: self.show_recipe(meal.name)))
        if saved and not self.target:
            day = button("Add to a day", lambda: self.day_menu(day, meal))
            day.setAccessibleName("Add %s to a day" % meal.name)
            row.addWidget(day, 1)
            box.addLayout(row)
            row = QHBoxLayout()
        if saved:
            pick = button("Pick", lambda: self.pick_saved(pick, meal), "pick", True)
            self.saved_buttons[meal.name] = pick
        else:
            pick = button("Pick", lambda: self.pick(meal.name), "pick", True)
            self.pick_buttons[meal.name] = pick
        pick.setAccessibleName("Pick " + meal.name)
        row.addWidget(pick, 1)
        box.addLayout(row)
        return f

    def pick(self, name, when=None):
        if self.target:
            day, meal = self.target
            self.p.week[day][meal] = name
            self.save()
            self.go_to(WEEK)
            return
        if not self.p.toggle_pick(when or self.when, name):
            self.tray_title.setText("That's 7 already. Click one below to take it off, or add these to your week.")
        else:
            self.save()
            self.refresh_tray()
        self.sync_picks()

    def sync_picks(self):
        for name, b in self.pick_buttons.items():
            on = not self.target and (self.when, name) in self.p.picks
            b.setChecked(on)
            b.setText("Picked" if on else "Pick")
        picked = {name for _, name in self.p.picks}
        for name, b in self.saved_buttons.items():
            on = not self.target and name in picked
            b.setChecked(on)
            b.setText("Picked" if on else "Pick")

    def pick_for_me(self):
        want = min(self.count.value(), MAX_PICKS - len(self.p.picks))
        got = self.p.pick_for_me(self.when, want)
        self.save()
        self.refresh_tray()
        self.sync_picks()
        if got < want:
            self.tray_title.setText("Only %d new %s matched. Pick another main item for more." % (
                got, "idea" if got == 1 else "ideas"))

    def refresh_tray(self):
        empty(self.slots)
        n = len(self.p.picks)
        self.tray_title.setText("Pick 1 to 7 meals" if not n else
                                "%d of 7 picked. Click one to take it off." % n)
        for i in range(MAX_PICKS):
            if i < n:
                when, name = self.p.picks[i]
                b = WrapButton(name, "full" + when, lambda _, pick=(when, name): self.unpick(*pick), 62)
                b.setToolTip("%s: click to take it off" % when)
            else:
                b = label(str(i + 1), "slot")
                b.setAlignment(Qt.AlignCenter)
                b.setMinimumHeight(62)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            self.slots.addWidget(b, 1)
        self.add_button.setEnabled(n > 0)
        self.auto_button.setEnabled(n < MAX_PICKS)

    def unpick(self, when, name):
        self.p.toggle_pick(when, name)
        self.save()
        # Rebuilding deletes the button being clicked, so wait until the click is over.
        QTimer.singleShot(0, self.refresh_tray)
        self.sync_picks()

    def add_to_week(self):
        placed, left = self.p.add_picks_to_week(self.start.currentText())
        self.save()
        self.refresh_tray()
        self.sync_picks()
        if left:
            QMessageBox.information(self, APP_NAME, "%d added. %d did not fit because those days are already planned, "
                                    "so %s still in your picks." % (placed, left, "it is" if left == 1 else "they are"))
        if placed:
            self.go_to(WEEK)

    # favorites -----------------------------------------------------------------
    def build_favorites(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(20, 16, 8, 0)
        box.setSpacing(12)
        row = QHBoxLayout()
        self.saved_segments = QButtonGroup(self)
        self.saved_choices = {}
        for key, text in [("All", "All favorites")] + [(m, m) for m in MEALS] + [("Mine", "My recipes")]:
            b = button(text, lambda key=key: self.set_saved_kind(key), "seg" + key, True)
            self.saved_segments.addButton(b)
            self.saved_choices[key] = b
            row.addWidget(b)
        self.saved_choices["All"].setChecked(True)
        row.addStretch()
        row.addWidget(button("Add from the web", self.add_from_web, "go"))
        row.addWidget(button("Write my own", self.write_own, "go"))
        row.addSpacing(12)
        box.addLayout(row)
        row = QHBoxLayout()
        self.saved_found = label("", "h2", True)
        row.addWidget(self.saved_found, 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name or ingredient")
        self.search.setAccessibleName("Search by name or ingredient")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(300)
        self.search.textChanged.connect(lambda *_: self.refresh_favorites())
        row.addWidget(self.search)
        row.addSpacing(12)
        box.addLayout(row)
        self.saved_grid = CardGrid()
        self.saved_scroll = scroller(self.saved_grid)
        box.addWidget(self.saved_scroll, 1)
        return page

    def set_saved_kind(self, key):
        self.saved_kind = key
        self.refresh_favorites()

    def refresh_favorites(self, said=""):
        """Show the favorites again. said is a message to show instead of the count."""
        kind, text = self.saved_kind, self.search.text()
        when = self.target[1] if self.target else kind if kind in MEALS else None
        for key, b in self.saved_choices.items():
            b.setEnabled(not self.target or key in (when, "Mine"))
            b.setChecked(key == ("Mine" if kind == "Mine" else when or "All"))
        found = self.p.saved_meals(when, text, kind == "Mine")
        what = ("recipe" if kind == "Mine" else "favorite") + ("" if len(found) == 1 else "s")
        if said:
            self.saved_found.setText(said)
        elif found:
            self.saved_found.setText("%d %s" % (len(found), what))
        elif text.strip():
            self.saved_found.setText('Nothing here matches "%s".' % text.strip())
        elif kind == "Mine":
            self.saved_found.setText("No recipes of your own here yet. Add one from the web, or write it in yourself.")
        else:
            self.saved_found.setText("No %sfavorites yet. Click the heart on any meal to keep it here." % (
                when.lower() + " " if when else ""))
        have = self.p.have()
        self.saved_buttons = {}
        self.saved_grid.show_cards([self.card(m, have, True) for m in found])
        self.sync_picks()

    def refresh_meals(self, said=""):
        """Show the ideas and favorites again after a heart or a recipe changed."""
        at = self.idea_scroll.verticalScrollBar().value()
        self.refresh_ideas()
        QTimer.singleShot(0, lambda: self.idea_scroll.verticalScrollBar().setValue(at))
        self.refresh_tray()
        self.refresh_favorites(said)
        if self.stack.currentIndex() == WEEK:
            self.refresh_week()

    def set_favorite(self, name, on):
        self.p.set_favorite(name, on)
        self.save(True)
        # Showing the cards again deletes the heart being clicked, so wait until the click is over.
        QTimer.singleShot(0, self.refresh_meals)

    def pick_saved(self, b, meal):
        """Pick from the favorites. A meal that is good for more than one time of day asks which."""
        picked = [w for w, n in self.p.picks if n == meal.name]
        when = self.saved_kind if self.saved_kind in meal.when else None
        if self.target or picked:
            for w in [None] if self.target else picked:
                self.pick(meal.name, w)
            return
        if not when and len(meal.when) > 1:
            menu = QMenu(self)
            actions = {menu.addAction("For " + m.lower()): m for m in meal.when}
            when = actions.get(menu.exec_(b.mapToGlobal(b.rect().bottomLeft())))
            if not when:
                self.sync_picks()
                return
        self.pick(meal.name, when or meal.when[0])

    def day_menu(self, b, meal):
        menu = QMenu(self)
        actions = {}
        for m in meal.when:
            part = menu.addMenu(m) if len(meal.when) > 1 else menu
            for d in DAYS:
                now = self.p.week[d][m]
                text = "%s %s: %s" % (d, m.lower(), now or "open")
                actions[part.addAction(text.replace("&", "&&"))] = (d, m)
        spot = actions.get(menu.exec_(b.mapToGlobal(b.rect().bottomLeft())))
        if spot:
            QTimer.singleShot(0, lambda: self.add_to_day(meal.name, *spot))

    def add_to_day(self, name, day, meal):
        now = self.p.week[day][meal]
        spot = "%s %s" % (day, meal.lower())
        if now == name:
            self.refresh_favorites("%s is already on %s." % (name, spot))
            return
        if now and not sure(self, "%s already has %s. Put %s there instead?" % (spot, now, name), "Replace it", "Keep it"):
            return
        self.p.week[day][meal] = name
        self.save()
        self.refresh_favorites("%s is on %s." % (name, spot))

    # the user's own recipes ------------------------------------------------------
    def add_from_web(self):
        d = LinkDialog(self)
        got = d.exec_() == QDialog.Accepted
        recipe, blank = d.recipe, d.write_it
        d.deleteLater()
        if not got:
            return
        if blank:
            note = "Copy the ingredients and steps from the page and paste them in."
        else:
            note = "Check that this looks right, then save it."
            if not recipe["name"]:
                note += " The name was not found, so type that in."
            if not recipe["serves"]:
                note += " The page did not say how many people it feeds, so set that too."
            if not recipe["steps"]:
                note += " No steps were found, so copy them from the page if you want them."
        self.write_own(recipe, note)

    def write_own(self, data=None, note=""):
        self.recipe_form("Add a recipe", data, None, note)

    def edit_recipe(self, name):
        self.recipe_form("Change recipe", self.p.meals[name].data, name, "")

    def recipe_form(self, title, data, old, note):
        d = RecipeDialog(self.p, self, title, data, old, note)
        d.exec_()
        answer = d.answer
        d.deleteLater()
        if not answer:
            return
        name = self.p.save_recipe(answer, old)
        self.save(True)
        if not old and self.stack.currentIndex() == FAVORITES:
            # Make sure the new one can be seen.
            if self.saved_kind in MEALS and self.saved_kind not in answer["when"]:
                self.saved_kind = "All"
            self.search.clear()
        self.refresh_meals("%s is saved." % name)

    def delete_recipe(self, name):
        spots = ["%s %s" % (d, m.lower()) for d, m, n in self.p.planned() if n == name]
        text = "Delete your recipe for %s? This can't be undone." % name
        if spots:
            text += "\n\nIt will also come off your week: %s." % ", ".join(spots)
        if not sure(self, text, "Delete it", "Keep it"):
            return False
        self.p.delete_recipe(name)
        self.save(True)
        self.refresh_meals("%s is deleted." % name)
        return True

    # my week -------------------------------------------------------------------
    def build_week(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(20, 16, 20, 16)
        box.setSpacing(12)
        row = QHBoxLayout()
        row.addWidget(label("My week", "h1"))
        row.addSpacing(12)
        row.addWidget(label("Click any spot to add, change or see a meal.", "soft"))
        row.addStretch()
        self.week_print = button("Print week and shopping list", self.print_week, "go")
        self.week_clear = button("Start a new week", self.new_week)
        row.addWidget(self.week_clear)
        row.addWidget(self.week_print)
        box.addLayout(row)
        inner = QWidget()
        inner.setObjectName("clear")
        self.week_grid = QGridLayout(inner)
        self.week_grid.setContentsMargins(0, 0, 8, 0)
        self.week_grid.setSpacing(8)
        for c in range(1, 4):
            self.week_grid.setColumnStretch(c, 1)
        for r in range(1, 8):
            self.week_grid.setRowStretch(r, 1)
        box.addWidget(scroller(inner), 1)
        return page

    def refresh_week(self):
        empty(self.week_grid)
        for c, m in enumerate(MEALS, 1):
            head = label(m, "tag" + m)
            head.setAlignment(Qt.AlignCenter)
            self.week_grid.addWidget(head, 0, c)
        for r, d in enumerate(DAYS, 1):
            self.week_grid.addWidget(label(d, "h2"), r, 0)
            for c, m in enumerate(MEALS, 1):
                name = self.p.week[d][m]
                b = WrapButton(name or "Add", ("full" + m) if name else "open",
                               lambda b, d=d, m=m: self.spot_clicked(b, d, m), 58)
                b.setAccessibleName("%s %s: %s" % (d, m.lower(), name or "nothing yet, add a meal"))
                self.week_grid.addWidget(b, r, c)
        some = bool(self.p.planned())
        self.week_print.setEnabled(some)
        self.week_clear.setEnabled(some)

    def spot_clicked(self, b, day, meal):
        name = self.p.week[day][meal]
        if not name:
            self.choose_for(day, meal)
            return
        menu = QMenu(self)
        actions = {
            menu.addAction("See the recipe"): lambda: self.show_recipe(name),
            menu.addAction("Give me a different idea"): lambda: self.swap(day, meal),
            menu.addAction("Choose another myself"): lambda: self.choose_for(day, meal),
            menu.addAction("Take out of favorites" if name in self.p.favorites else "Save to favorites"):
                lambda: self.set_favorite(name, name not in self.p.favorites),
            menu.addAction("Take it off"): lambda: self.remove(day, meal),
        }
        chosen = menu.exec_(b.mapToGlobal(b.rect().bottomLeft()))
        if chosen:
            QTimer.singleShot(0, actions[chosen])

    def swap(self, day, meal):
        if not self.p.swap(day, meal):
            tell(self, "There are no other %s ideas for what you picked. Choose another main item under Find meals."
                 % meal.lower())
        self.save()
        self.refresh_week()

    def remove(self, day, meal):
        self.p.week[day][meal] = None
        self.save()
        self.refresh_week()

    def new_week(self):
        ask = QMessageBox(QMessageBox.Question, APP_NAME, "Clear every meal from this week?", parent=self)
        yes = ask.addButton("Clear the week", QMessageBox.AcceptRole)
        ask.setDefaultButton(ask.addButton("Keep it", QMessageBox.RejectRole))
        ask.exec_()
        if ask.clickedButton() is yes:
            self.p.clear_week()
            self.save()
            self.refresh_week()

    def choose_for(self, day, meal):
        self.target = (day, meal)
        self.when = meal
        for b in self.segments.buttons():
            b.setChecked(b.text() == meal)
            b.setEnabled(b.text() == meal)
        self.banner_text.setText("Pick a meal for %s %s from Find meals or Favorites" % (day, meal.lower()))
        self.banner.show()
        self.auto.hide()
        self.tray.hide()
        self.refresh_ideas()
        self.go_to(FIND)

    def stop_target(self):
        self.target = None
        for b in self.segments.buttons():
            b.setEnabled(True)
        self.banner.hide()
        self.auto.show()
        self.sync_picks()

    # shopping list -------------------------------------------------------------
    def build_shop(self):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(20, 16, 20, 16)
        box.setSpacing(12)
        row = QHBoxLayout()
        row.addWidget(label("Shopping list", "h1"))
        row.addStretch()
        self.shop_copied = label("", "soft")
        row.addWidget(self.shop_copied)
        self.copied_timer = QTimer(self, singleShot=True, interval=6000)
        self.copied_timer.timeout.connect(self.shop_copied.clear)
        self.shop_copy = button("Copy list", self.copy_shop)
        self.shop_copy.setToolTip("Copies what is left to buy, so you can paste it into a text message, email or note")
        row.addWidget(self.shop_copy)
        self.shop_print = button("Print shopping list", lambda: self.print_html(self.shop_html()), "go")
        row.addWidget(self.shop_print)
        box.addLayout(row)
        self.shop_note = label("", "soft", True)
        box.addWidget(self.shop_note)
        inner = QWidget()
        inner.setObjectName("clear")
        self.shop_box = QHBoxLayout(inner)
        self.shop_box.setContentsMargins(0, 0, 8, 0)
        self.shop_box.setSpacing(12)
        box.addWidget(scroller(inner), 1)
        return page

    def refresh_shop(self):
        empty(self.shop_box)
        planned = self.p.planned()
        self.shop_print.setEnabled(bool(planned))
        self.shop_copy.setEnabled(bool(planned))
        self.shop_copied.clear()
        if not planned:
            self.shop_note.setText("Add meals to your week and everything you need to buy shows up here.")
            return
        self.shop_note.setText("For the %d %s in your week, feeding %s. Check things off as you get them." % (
            len(planned), "meal" if len(planned) == 1 else "meals", self.people_text()))
        aisles, on_hand, staples = self.p.shopping()
        panels = []
        for aisle, items in aisles.items():
            f, box = frame("panel", QVBoxLayout, (16, 12, 16, 12), 2)
            box.addWidget(label(aisle, "h2"))
            for name, line in items:
                c = QCheckBox(line)
                c.setChecked(name in self.p.got)
                c.toggled.connect(lambda on, name=name: self.got(name, on))
                box.addWidget(c)
            panels.append((len(items) + 2, f))
        for title, words in (("You said you have these", [l for _, l in on_hand]),
                             ("Check the cupboard for", staples)):
            if words:
                f, box = frame("panel", QVBoxLayout, (16, 12, 16, 12), 4)
                box.addWidget(label(title, "h2"))
                box.addWidget(label("\n".join(words) if words is not staples else ", ".join(words), "", True))
                panels.append((len(words) + 2 if words is not staples else 4, f))
        columns = [[0, QVBoxLayout()] for _ in range(3)]
        for size, f in panels:
            col = min(columns, key=lambda c: c[0])
            col[0] += size
            col[1].addWidget(f)
        for _, layout in columns:
            layout.setSpacing(12)
            layout.addStretch()
            self.shop_box.addLayout(layout, 1)

    def got(self, name, on):
        if on and name not in self.p.got:
            self.p.got.append(name)
        elif not on and name in self.p.got:
            self.p.got.remove(name)
        self.save()

    # recipes and printing --------------------------------------------------------
    def recipe_html(self, name):
        m = self.p.meals[name]
        have = self.p.have()
        items = "".join("</ul><p><b>%s</b></p><ul>" % html.escape(i.line) if i.heading else "<li>%s%s</li>" % (html.escape(i.text(self.p.people, m.serves)), " <i>(have it)</i>" if i.name in have else "")
                        for i in m.ingredients)
        steps = "".join("<li style='margin-bottom:6px'>%s</li>" % html.escape(s) for s in m.steps)
        swaps = self.p.swaps([i.name for i in m.ingredients])
        note = "".join("<p><b>Use your %s in place of the %s.</b></p>" % (html.escape(a.lower()), html.escape(list_name(b)))
                       for a, b in swaps)
        if any(b in MAINS[k][1] for _, b in swaps for k in MAINS):
            note += "<p>Cook chicken, turkey and other birds to 165°F and other ground meat to 160°F.</p>"
        if self.p.people != m.serves:
            note += "<p><i>The amounts below are for %s. The steps are written for %d, so change any numbers in them, like " \
                    "\"4 patties\" or \"1/2 cup water\", to match. %s</i></p>" % (
                        self.people_text(), m.serves,
                        "Use a bigger pan or a second one. A bigger batch can take longer to cook."
                        if self.p.people > m.serves else
                        "Use a smaller pan. A smaller batch can cook faster, so check it early.")
        feeds = "feeds about %d" % self.p.people
        out = "<h2>%s</h2><p>%s</p>" % (html.escape(m.name), "%s, %s" % (m.time_text, feeds) if m.time_text else feeds.capitalize())
        out += note
        if items:
            out += "<h3>What you need</h3><ul>%s</ul>" % items
        if steps:
            out += "<h3>How to make it</h3><ol>%s</ol>" % steps
        if m.link:
            out += "<p>From <a href='%s'>%s</a></p>" % (html.escape(m.link), html.escape(m.link))
        return out

    def show_recipe(self, name):
        d = QDialog(self)
        d.setWindowTitle(name)
        d.resize(620, 640)
        box = QVBoxLayout(d)
        view = QTextBrowser()
        view.setOpenExternalLinks(True)
        view.setHtml(self.recipe_html(name))
        box.addWidget(view)
        row = QHBoxLayout()
        row.addWidget(button("Print recipe", lambda: self.print_html(self.recipe_html(name))))
        after = []
        if self.p.meals[name].own:
            row.addWidget(button("Change", lambda: (after.append(self.edit_recipe), d.accept())))
            row.addWidget(button("Delete", lambda: (after.append(self.delete_recipe), d.accept())))
        row.addStretch()
        row.addWidget(HeartButton(name, name in self.p.favorites, self.set_favorite))
        close = button("Close", d.accept, "go")
        close.setDefault(True)
        row.addWidget(close)
        box.addLayout(row)
        d.exec_()
        d.deleteLater()
        for do in after:
            do(name)

    def shop_html(self):
        aisles, on_hand, staples = self.p.shopping()
        out = "<h2>Shopping list</h2><p>Feeding %s</p>" % self.people_text()
        for aisle, items in aisles.items():
            lines = "".join("<br>%s %s" % ("\u2611" if n in self.p.got else "\u2610", html.escape(l)) for n, l in items)
            out += "<p><b>%s</b>%s</p>" % (html.escape(aisle), lines)
        if on_hand:
            out += "<p><b>You said you have these</b><br>%s</p>" % html.escape(", ".join(l for _, l in on_hand))
        if staples:
            out += "<p><b>Check the cupboard for</b><br>%s</p>" % html.escape(", ".join(staples))
        return out

    def shop_text(self):
        """The list in plain words, for pasting. Leaves out what is checked off."""
        aisles, on_hand, staples = self.p.shopping()
        parts = ["Shopping list\nFeeding %s" % self.people_text()]
        for aisle, items in aisles.items():
            left = ["- " + line for name, line in items if name not in self.p.got]
            if left:
                parts.append("\n".join([aisle] + left))
        if len(parts) == 1:
            parts.append("Nothing left to buy.")
        if on_hand:
            parts.append("\n".join(["You said you have these"] + ["- " + line for _, line in on_hand]))
        if staples:
            parts.append("Check the cupboard for\n" + ", ".join(staples))
        return "\n\n".join(parts)

    def copy_shop(self):
        QApplication.clipboard().setText(self.shop_text())
        self.shop_copied.setText("Copied. Paste it into a text, email or note.")
        self.copied_timer.start()

    def week_html(self):
        rows = "".join("<tr><td><b>%s</b></td>%s</tr>" % (d, "".join(
            "<td>%s</td>" % html.escape(self.p.week[d][m] or "") for m in MEALS)) for d in DAYS)
        head = "".join("<th width='26%%'>%s</th>" % m for m in MEALS)
        return ("<h2>Meals this week</h2><table border='1' cellspacing='0' cellpadding='7' width='100%%'>"
                "<tr><th width='22%%'></th>%s</tr>%s</table>" % (head, rows))

    def print_week(self):
        self.print_html(self.week_html() + "<div style='page-break-before:always'>%s</div>" % self.shop_html())

    def print_html(self, body):
        printer = QPrinter(QPrinter.HighResolution)
        printer.setDocName(APP_NAME)
        dialog = QPrintDialog(printer, self)
        if dialog.exec_() == QDialog.Accepted:
            make_document(body).print_(printer)


def make_document(body):
    doc = QTextDocument()
    doc.setDefaultFont(QFont(QApplication.font().family(), 11))
    doc.setHtml(body)
    return doc


def make_app(argv):
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    if sys.platform == "win32":
        # Gives the taskbar button this app's own icon.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("sclarady.7daymealplanner")
    app = QApplication(argv)
    if sys.platform == "win32":
        app.setFont(QFont("Segoe UI", 10))
    app.setApplicationName("seven-day-meals")
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName("seven-day-meals")
    app.setStyle("Fusion")
    # Fixed colors, so a dark desktop theme cannot make words unreadable.
    pal = QPalette(QColor(PAGE))
    for role, color in ((QPalette.Window, PAGE), (QPalette.Base, "#FFFFFF"), (QPalette.Text, INK),
                        (QPalette.WindowText, INK), (QPalette.ButtonText, INK), (QPalette.Button, "#FFFFFF"),
                        (QPalette.Highlight, PINE), (QPalette.HighlightedText, "#FFFFFF")):
        pal.setColor(role, QColor(color))
    app.setPalette(pal)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(HERE / "icon.png")))
    return app


def main():
    if "--version" in sys.argv:
        print(APP_NAME, VERSION)
        return 0
    app = make_app(sys.argv)
    folder = QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)
    try:
        meals = load_meals(HERE / "meals.txt")
    except (OSError, ValueError) as err:
        QMessageBox.critical(None, APP_NAME, "The meal ideas could not be opened.\n\n%s" % err)
        return 1
    window = Window(Planner(meals, os.path.join(folder, "seven-day-meals", "plan.json")))
    room = app.primaryScreen().availableGeometry()
    window.setMinimumSize(min(1080, room.width()), min(620, room.height() - 40))
    window.resize(min(1240, room.width()), min(820, room.height() - 40))
    window.show()
    window.updates.start()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
