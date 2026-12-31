"""
src/ui_prefs.py
---------------
Small JSON store for GUI choices that survive a restart (theme, scheme colours).

A missing, damaged or outdated file never stops the program: unknown keys and
values of the wrong type fall back to the defaults.
"""
import copy
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

PREFS_PATH = Path("data/ui_prefs.json")
DEFAULTS = {
    "language": "",              # empty = the language of the system
    "theme": "embossed",
    "palette": "ocean",
    "colour_groups": False,
    "layouts": {},               # shape -> group layout, where the user chose one
}


def load_prefs(path: Path = PREFS_PATH) -> dict:
    """Return the saved choices on top of the defaults."""
    prefs = copy.deepcopy(DEFAULTS)
    try:
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return prefs
    except (OSError, ValueError) as exc:
        logger.warning("GUI preferences ignored (%s): %s", path, exc)
        return prefs
    if isinstance(saved, dict):
        for key, default in DEFAULTS.items():
            if type(saved.get(key)) is type(default):
                prefs[key] = saved[key]
    return prefs


def save_prefs(prefs: dict, path: Path = PREFS_PATH) -> None:
    """Write the choices; a failure is logged, not raised."""
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(prefs, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        logger.warning("GUI preferences not saved (%s): %s", path, exc)
