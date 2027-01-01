"""
installer/launcher.py
---------------------
Entry point of the packaged program (see ``neural_mosaic.spec``).

Without arguments it opens the window. ``--self-test FOLDER`` runs without a
window: it indexes the pictures in FOLDER/tiles, builds one photo mosaic and
one symbol mosaic from FOLDER/input.jpg, exports a page to zoom into and writes
FOLDER/result.json. The exit code is 0 only when everything worked, so a build
can be checked by a script. Set NEURAL_MOSAIC_HOME to keep the test away from the user's data.
"""
import json
import multiprocessing
import os
import sys
import time
import traceback
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"


def write_to(log: Path) -> None:
    """Send everything printed to a file, new at every start.

    A program without a console has no output streams at all, and libraries
    that print while they are imported would stop it.
    """
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        stream = open(log, "w", encoding="utf-8", errors="replace", buffering=1)
    except OSError:
        stream = open(os.devnull, "w", encoding="utf-8")
    sys.stdout = sys.stderr = stream


def open_window() -> None:
    """Start the program as the user sees it."""
    from src.app_paths import USER_DIR
    write_to(USER_DIR / "last_run.log")
    from src.app_icon import set_app_id
    from src.gui import App
    set_app_id()
    App().mainloop()


def try_download() -> str:
    """Fetch one photo as the pack download does. Reported only: no network is no fault."""
    from src.net import new_session
    from src.photo_packs import SERVER, pack_rows
    try:
        row = pack_rows(5000)[0]
        address = f"{SERVER}/{row['split']}/{int(row['id']):012d}.jpg"
        reply = new_session().get(address, timeout=20)
        return f"HTTP {reply.status_code}, {len(reply.content)} bytes"
    except Exception as exc:
        return f"failed: {exc}"


def self_test(folder: Path) -> int:
    """Exercise the engines and the packaged files; return the exit code."""
    folder = folder.resolve()
    write_to(folder / "log.txt")
    report = {"ok": False, "frozen": bool(getattr(sys, "frozen", False))}
    start = time.time()
    try:
        from src.app_paths import RESOURCES, USER_DIR, enter_user_dir
        enter_user_dir()
        report.update(resources=str(RESOURCES), user_dir=str(USER_DIR), cwd=str(Path.cwd()))

        import src.gui  # noqa: F401  (every import the window needs)
        from src.engine_smart import SmartEngine
        from src.engine_typo import TypoEngine
        from src.i18n import languages
        from src.indexer_smart import SmartIndexer
        from src import indexer_typo
        from src.photo_packs import LIST_DIR
        from src.tools.make_dzi import make_dzi

        report["languages"] = sorted(languages())
        report["pack_lists"] = len(list(LIST_DIR.glob("*.csv.gz")))
        SmartIndexer(library_path=folder / "tiles").run()
        SmartEngine().create_mosaic(str(folder / "input.jpg"), str(folder / "smart.jpg"),
                                    "2K", "spectre", 1.0, grout_preset="thin")
        page = make_dzi(folder / "smart.jpg", folder / "zoom")
        indexer_typo.main()
        TypoEngine().process(str(folder / "input.jpg"), str(folder / "typo.png"), "4K")
        report["download"] = try_download()
        report["ok"] = all(p.is_file() for p in (folder / "smart.jpg", folder / "typo.png", page))
    except Exception:
        report["error"] = traceback.format_exc()
    report["seconds"] = round(time.time() - start, 1)
    (folder / "result.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        sys.exit(self_test(Path(sys.argv[2])))
    open_window()
