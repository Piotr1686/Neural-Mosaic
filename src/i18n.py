"""
src/i18n.py
-----------
Interface languages. English texts live in the code and are the keys; every
other language is one file, ``assets/lang/<code>.json``, so adding a language
needs no change in the program. A missing translation shows the English text.

Widgets also hold texts the program reads back (e.g. "Grout: thin"); those go
through ``to_english`` first, so the logic never depends on the language.
"""
import json
import logging
import os
import sys
from pathlib import Path

import customtkinter as ctk

logger = logging.getLogger(__name__)

LANG_DIR = Path(__file__).resolve().parent.parent / "assets" / "lang"
ENGLISH = "en"
NAME_KEY = "_name"          # the language's own name, shown in the picker

_table: dict = {}
_reverse: dict = {}
_current = ENGLISH


def _load(code: str) -> dict:
    try:
        data = json.loads((LANG_DIR / f"{code}.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError) as exc:
        logger.warning("Language %s not loaded: %s", code, exc)
        return {}


def languages() -> dict:
    """``{code: name}`` of the available languages, English first."""
    found = {ENGLISH: "English"}
    for path in sorted(LANG_DIR.glob("*.json")):
        found[path.stem] = _load(path.stem).get(NAME_KEY, path.stem)
    return found


def system_language() -> str:
    """The language of the system, if the program has it; otherwise English."""
    if sys.platform == "win32":
        import ctypes
        import locale
        code = locale.windows_locale.get(
            ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")[:2]
    else:
        code = next((os.environ[v] for v in ("LC_ALL", "LC_MESSAGES", "LANG")
                     if os.environ.get(v)), "")[:2]
    return code if code in languages() else ENGLISH


def current_language() -> str:
    return _current


def set_language(code: str) -> str:
    """Switch to *code* (empty = the system's). Returns the language in use."""
    global _table, _reverse, _current
    code = code or system_language()
    _table = {} if code == ENGLISH else _load(code)
    _current = code if _table else ENGLISH
    _reverse = {v: k for k, v in _table.items() if not k.startswith("_")}
    return _current


def number(value) -> str:
    """A number as the language writes it: 5,000 and 0.8, or 5 000 and 0,8."""
    text = f"{value:,}" if isinstance(value, int) else f"{value:,.1f}"
    marks = {",": _table.get("_thousands", ","), ".": _table.get("_decimal", ".")}
    return "".join(marks.get(c, c) for c in text)


def tr(text: str, **values) -> str:
    """The text in the current language, with ``{name}`` fields filled in."""
    text = _table.get(text, text)
    if not values:
        return text
    return text.format(**{k: number(v) if isinstance(v, (int, float)) else v
                          for k, v in values.items()})


def to_english(text: str) -> str:
    """The English original of a text shown in the current language."""
    return _reverse.get(text, text)


def retranslate(root, code: str) -> str:
    """Switch the language and update the fixed texts of all widgets in *root*.

    Texts with numbers in them are not found in the table; whoever wrote them
    has to write them again.
    """
    shown = []
    _collect(root, shown)
    originals = [(w, option, _english(w, option)) for w, option in shown]
    chosen = [(w, to_english(w.get())) for w in dict.fromkeys(w for w, _ in shown)
              if isinstance(w, _CHOICES)]
    tabs = [(w, [(name, to_english(name)) for name in list(w._tab_dict)],
             to_english(w.get())) for w in _tabviews(root)]
    used = set_language(code)
    for widget, option, english in originals:
        new = [tr(v) for v in english] if isinstance(english, list) else tr(english)
        if new != widget.cget(option):
            widget.configure(**{option: new})
    for widget, english in chosen:
        if widget.get() != tr(english):
            widget.set(tr(english))
    for view, names, active in tabs:
        for old, english in names:
            if old != tr(english):
                view.rename(old, tr(english))
        # Not view.set(): 100 ms later it hides every tab but the one it was
        # given, even if another has been opened since. The open tab stays.
        view._current_name = tr(active)
        view._segmented_button.set(tr(active))
    return used


_CHOICES = (ctk.CTkSegmentedButton, ctk.CTkOptionMenu, ctk.CTkComboBox)
_TEXTS = (ctk.CTkLabel, ctk.CTkButton, ctk.CTkCheckBox)


def _english(widget, option):
    value = widget.cget(option)
    if isinstance(value, (list, tuple)):
        return [to_english(v) for v in value]
    return to_english(value or "")


def _collect(widget, out: list):
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkTabview):
            for tab in child._tab_dict.values():
                _collect(tab, out)
            continue                # its own buttons are renamed with the tabs
        if isinstance(child, _CHOICES):
            out.append((child, "values"))
            continue
        if isinstance(child, _TEXTS):
            out.append((child, "text"))
        elif isinstance(child, ctk.CTkEntry):
            out.append((child, "placeholder_text"))
        _collect(child, out)


def _tabviews(widget) -> list:
    found = []
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkTabview):
            found.append(child)
        else:
            found += _tabviews(child)
    return found
