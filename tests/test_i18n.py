"""Interface languages: complete tables and a lossless switch."""
import ast
import json
import re
import string
import tkinter
from pathlib import Path

import customtkinter as ctk
import pytest

from src import i18n
from src.font_groups import GROUP_LABELS
from src.grout import color_names, style_names
from src.shape_groups import DEFAULT_LAYOUT, layout_titles
from src.themes import THEMES

TABLES = {p.stem: json.loads(p.read_text(encoding="utf-8"))
          for p in i18n.LANG_DIR.glob("*.json")}
GUI = Path(i18n.__file__).with_name("gui.py")
# Shown the same in every language.
SAME = {"", "0.5", "NEURAL\nMOSAIC"}


@pytest.fixture(autouse=True)
def english():
    yield
    i18n.set_language("en")


def _strings(node):
    return [n.value for n in ast.walk(node)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _gui_texts() -> set:
    """Every text the window can show, read from the source."""
    found = set()
    shows = {"log": 0, "tr": 0, "_say": 1, "_set_status": 0,
             "_show_placeholder": 1, "_lib_show_placeholder": 0}
    for node in ast.walk(ast.parse(GUI.read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if name in shows and len(node.args) > shows[name]:
            arg = node.args[shows[name]]
            if isinstance(arg, ast.Constant):
                found.add(arg.value)
        if name in ("_make_quickstart_frame", "_make_info_banner"):
            for arg in (*node.args, *(kw.value for kw in node.keywords)):
                found.update(_strings(arg))
        if name == "add":
            found.update(_strings(node) if len(node.args) == 1 else ())
        for kw in node.keywords:
            if kw.arg in ("text", "placeholder_text", "values"):
                if isinstance(kw.value, ast.Constant):
                    found.add(kw.value.value)
                elif isinstance(kw.value, ast.List):
                    found.update(e.value for e in kw.value.elts
                                 if isinstance(e, ast.Constant))
    found |= {f"Style: {s}" for s in style_names()}
    found |= {f"Color: {c}" for c in color_names()}
    found |= set(GROUP_LABELS.values()) | {t.label for t in THEMES.values()}
    found |= {t for s in DEFAULT_LAYOUT for t in layout_titles(s).values()}
    return {t for t in found if t not in SAME and re.search("[A-Za-z]{2}", t)}


def _fields(text):
    return {f for _, f, _, _ in string.Formatter().parse(text) if f}


def test_texts_are_found():
    assert len(_gui_texts()) > 200


@pytest.mark.parametrize("code", TABLES)
def test_table_is_complete(code):
    assert sorted(_gui_texts() - set(TABLES[code])) == []


@pytest.mark.parametrize("code", TABLES)
def test_fields_match(code):
    for english, text in TABLES[code].items():
        if "{" in english:
            assert _fields(english) == _fields(text), english


@pytest.mark.parametrize("code", TABLES)
def test_translations_lead_back(code):
    """Two English texts with one translation could not be told apart."""
    i18n.set_language(code)
    for english in TABLES[code]:
        if not english.startswith("_"):
            assert i18n.to_english(i18n.tr(english)) == english


def test_numbers():
    assert i18n.tr("{n} images", n=454758) == "454,758 images"
    i18n.set_language("pl")
    assert i18n.tr("{n} images", n=454758) == "Zdjęć: 454\u00a0758"
    assert i18n.number(0.75) == "0,8"


def test_unknown_language_falls_back_to_english():
    assert i18n.set_language("xx") == "en"
    assert i18n.tr("Groups") == "Groups"


def test_switching_widgets_keeps_the_choice():
    try:
        root = ctk.CTk()
    except tkinter.TclError:
        pytest.skip("no display")
    try:
        root.withdraw()
        called = []
        tabs = ctk.CTkTabview(root)
        first = tabs.add("Smart Photo Mosaic")
        tabs.add("Tile Library")
        tabs.set("Tile Library")
        label = ctk.CTkLabel(first, text="Tile Shape")
        menu = ctk.CTkOptionMenu(first, values=["Off", "Grout: thin"],
                                 command=called.append)
        menu.set("Grout: thin")
        level = ctk.CTkSegmentedButton(first, values=["Each tile", "Groups"],
                                       command=called.append)
        level.set("Groups")
        root.after(200, root.quit)          # CTkTabview.set() finishes later
        root.mainloop()
        i18n.retranslate(root, "pl")
        assert label.cget("text") == "Kształt kafelka"
        assert (menu.get(), level.get()) == ("Fuga: cienka", "Grupy")
        assert menu.cget("values") == ["Brak", "Fuga: cienka"]
        assert tabs.get() == "Biblioteka zdjęć"
        i18n.retranslate(root, "en")
        tabs._segmented_button_callback("Smart Photo Mosaic")
        root.after(200, root.quit)
        root.mainloop()
        assert first.winfo_manager()        # still shown after the switch
        tabs.set("Tile Library")
        assert label.cget("text") == "Tile Shape"
        assert (menu.get(), level.get()) == ("Grout: thin", "Groups")
        assert tabs.get() == "Tile Library"
        assert called == []
    finally:
        root.destroy()
