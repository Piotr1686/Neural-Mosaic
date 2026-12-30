"""
src/app_icon.py
---------------
The program's icon and artwork (a spectre tile), and putting the icon on windows.

The files are drawn by ``python -m src.tools.gen_app_icon``. A missing file or
a system other than Windows only means no icon: the program starts anyway.
"""
import logging
import sys
import tkinter
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

ICON_DIR = Path(__file__).resolve().parent.parent / "assets" / "icon"
ICON_FILE = ICON_DIR / "app.ico"
LOGO_FILE = ICON_DIR / "logo.png"
NEON_FILE = ICON_DIR / "neon.png"

_APP_ID = "NeuralMosaic.Desktop"
_AFTER_CTK_MS = 300     # CTkToplevel puts its own icon on after 200 ms


def set_app_id() -> None:
    """Give the taskbar button our icon, not Python's. Call before any window."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(_APP_ID)
    except (AttributeError, OSError) as exc:
        logger.warning("Taskbar icon not set: %s", exc)


def set_window_icon(window) -> None:
    """Put the icon on a window, again once customtkinter has set its own."""
    if sys.platform != "win32" or not ICON_FILE.is_file():
        return

    def put():
        try:
            if window.winfo_exists():
                window.iconbitmap(str(ICON_FILE))
        except tkinter.TclError as exc:
            logger.warning("Window icon not set: %s", exc)

    put()
    window.after(_AFTER_CTK_MS, put)


def load_art(path: Path) -> Image.Image | None:
    """The picture, or None when the file is missing or damaged."""
    try:
        with Image.open(path) as img:
            return img.convert("RGBA")
    except OSError as exc:
        logger.warning("Artwork not loaded: %s", exc)
        return None
