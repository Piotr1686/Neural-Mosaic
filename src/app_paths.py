"""
src/app_paths.py
----------------
Where the program finds its own files and where it keeps the user's.

RESOURCES  the program's files (``assets/``): only read, because an installed
           program may not write there, and an AppImage is mounted under a
           different path at every start.
USER_DIR   the photo library, indexes, settings and thumbnails (``data/``):
             run from source         the project folder, as always
             installed on Windows    %LOCALAPPDATA%/Neural-Mosaic
             installed on Linux      $XDG_DATA_HOME or ~/.local/share, neural-mosaic
             portable (ZIP)          next to the program, if portable.txt is there
           The variable NEURAL_MOSAIC_HOME overrides all of these.

The rest of the program uses relative paths such as ``data/smart_index.pkl``,
also inside the indexes. The window program calls ``enter_user_dir`` first, so
they all mean USER_DIR, and a moved or renamed folder keeps working. Command
line tools stay in the current folder, where their arguments point.
"""
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

HOME_VARIABLE = "NEURAL_MOSAIC_HOME"
PORTABLE_MARK = "portable.txt"

RESOURCES = Path(__file__).resolve().parent.parent


def find_user_dir(env=os.environ, platform: str = sys.platform,
                  frozen: bool = getattr(sys, "frozen", False),
                  program: str = sys.executable) -> Path:
    """The folder for the user's data, not created yet."""
    if env.get(HOME_VARIABLE):
        return Path(env[HOME_VARIABLE]).expanduser().resolve()
    if not frozen:
        return RESOURCES
    beside = Path(program).resolve().parent
    if (beside / PORTABLE_MARK).is_file():
        return beside
    if platform == "win32":
        base = env.get("LOCALAPPDATA")
        return (Path(base) if base else Path.home() / "AppData" / "Local") / "Neural-Mosaic"
    base = Path(env.get("XDG_DATA_HOME") or "")
    if not base.is_absolute():              # the XDG standard: ignore such a value
        base = Path.home() / ".local" / "share"
    return base / "neural-mosaic"


USER_DIR = find_user_dir()


def enter_user_dir() -> None:
    """Make relative paths mean USER_DIR and read its ``.env``. Call first."""
    if USER_DIR != RESOURCES:
        USER_DIR.mkdir(parents=True, exist_ok=True)
        os.chdir(USER_DIR)
    load_dotenv(USER_DIR / ".env")


def open_folder(folder: Path) -> None:
    """Show a folder in the system's file manager."""
    if sys.platform == "win32":
        os.startfile(folder)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])


def to_stored(path) -> str:
    """A path for an index: relative for the program's own files."""
    path = Path(path)
    return str(path.relative_to(RESOURCES) if path.is_relative_to(RESOURCES) else path)


def from_stored(path: str) -> str:
    """The usable form of a path written by ``to_stored``."""
    if Path(path).exists():
        return path
    ours = RESOURCES / path
    return str(ours) if ours.exists() else path
