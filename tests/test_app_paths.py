"""Where the program keeps the user's data (src/app_paths.py)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src import app_paths as ap
from src import i18n

REPO = Path(__file__).resolve().parent.parent


def _find(tmp_path, platform="win32", frozen=True, **env):
    return ap.find_user_dir(env=env, platform=platform, frozen=frozen,
                            program=str(tmp_path / "app" / "Neural-Mosaic.exe"))


def test_from_source_everything_stays_in_the_project(tmp_path):
    assert _find(tmp_path, frozen=False, LOCALAPPDATA=str(tmp_path)) == REPO


def test_installed_on_windows(tmp_path):
    assert _find(tmp_path, LOCALAPPDATA=str(tmp_path)) == tmp_path / "Neural-Mosaic"


def test_installed_on_linux(tmp_path):
    assert (_find(tmp_path, "linux", XDG_DATA_HOME=str(tmp_path))
            == tmp_path / "neural-mosaic")
    default = Path.home() / ".local" / "share" / "neural-mosaic"
    assert _find(tmp_path, "linux") == default
    assert _find(tmp_path, "linux", XDG_DATA_HOME="not/absolute") == default


@pytest.mark.parametrize("platform", ["win32", "linux"])
def test_portable_version_keeps_data_beside_the_program(tmp_path, platform):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / ap.PORTABLE_MARK).touch()
    assert _find(tmp_path, platform, LOCALAPPDATA=str(tmp_path)) == (tmp_path / "app").resolve()


def test_variable_wins(tmp_path):
    home = tmp_path / "mine"
    for frozen in (True, False):
        assert _find(tmp_path, frozen=frozen, NEURAL_MOSAIC_HOME=str(home)) == home.resolve()


def test_own_fonts_are_stored_without_the_program_folder(tmp_path):
    font = sorted((REPO / "assets" / "fonts").glob("*.ttf"))[0]
    stored = ap.to_stored(font)
    assert not Path(stored).is_absolute()
    assert Path(ap.from_stored(stored)).samefile(font)
    foreign = str(tmp_path / "mine.ttf")
    assert ap.to_stored(foreign) == ap.from_stored(foreign) == foreign


def test_own_fonts_get_their_own_group(tmp_path, monkeypatch):
    from src import indexer_typo
    from src.engine_typo import TypoEngine
    monkeypatch.chdir(tmp_path)
    bundled = sorted((REPO / "assets" / "fonts").glob("*.ttf"))[0]
    mine, broken = tmp_path / "Mine.TTF", tmp_path / "broken.ttf"
    mine.write_bytes(bundled.read_bytes())
    broken.write_bytes(b"not a font")
    assert indexer_typo.add_own_fonts([mine, broken, bundled]) == 2
    # The copy of a bundled font is not indexed a second time.
    assert [p.name for p in indexer_typo.own_fonts()] == ["Mine.TTF"]

    (tmp_path / "bundled").mkdir()
    (tmp_path / "bundled" / bundled.name).write_bytes(bundled.read_bytes())
    monkeypatch.setattr(indexer_typo, "FONTS_DIR", tmp_path / "bundled")
    indexer_typo.main()
    fonts = {Path(i["font"]) for i in TypoEngine(selected_groups=["H_own"]).library}
    assert fonts == {Path("data/fonts/Mine.TTF")}
    assert len({i["font"] for i in TypoEngine().library}) == 2


def test_language_of_a_linux_system(monkeypatch):
    monkeypatch.setattr(i18n.sys, "platform", "linux")
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    assert i18n.system_language() == "en"
    monkeypatch.setenv("LANG", "pl_PL.UTF-8")
    assert i18n.system_language() == "pl"
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    assert i18n.system_language() == "en"


_SCRIPT = """
import sys
from pathlib import Path
from src.app_paths import enter_user_dir, USER_DIR
enter_user_dir()
import numpy as np
from PIL import Image
from src import indexer_typo
from src.engine_smart import SmartEngine, HIRES_DIR
from src.engine_typo import TypoEngine
from src.indexer_smart import SmartIndexer
from src.library_dirs import PACK_DIR
from src.ui_prefs import load_prefs, save_prefs

assert Path.cwd() == USER_DIR and USER_DIR in HIRES_DIR.parents
if sys.argv[1] == "build":
    rng = np.random.default_rng(0)
    PACK_DIR.mkdir(parents=True)
    for i in range(30):
        Image.new("RGB", (60, 60), tuple(rng.integers(0, 255, 3).tolist())).save(
            PACK_DIR / f"t{i}.png")
    Image.new("RGB", (120, 90), (90, 140, 60)).save("in.png")
    SmartIndexer().run()
    fonts = sorted(indexer_typo.FONTS_DIR.glob("*.ttf"))[:2]
    class Two:
        exists = staticmethod(lambda: True)
        glob = staticmethod(lambda p: fonts if p == "*.ttf" else [])
    indexer_typo.FONTS_DIR = Two
    indexer_typo.main()
    save_prefs({**load_prefs(), "theme": "kept"})
assert load_prefs()["theme"] == "kept"
engine = SmartEngine()
assert len(engine.paths) == 30
assert not any(Path(p).is_absolute() for p in engine.paths)
engine._do_render(Image.open("in.png").convert("RGB"), "square", .3)
typo = TypoEngine()
assert typo.library and all(Path(i["font"]).is_file() for i in typo.library)
"""


def test_installed_program_works_from_its_folder_even_after_a_move(tmp_path):
    """The whole path: both indexes, settings and a render outside the project."""
    before = {p.name: p.stat().st_mtime_ns for p in (REPO / "data").glob("*")}
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    def run(step, home):
        env = {**os.environ, ap.HOME_VARIABLE: str(home), "PYTHONPATH": str(REPO),
               "PYTHONIOENCODING": "utf-8"}
        done = subprocess.run([sys.executable, "-c", _SCRIPT, step], cwd=elsewhere,
                              env=env, capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0, done.stderr[-2000:]

    home = tmp_path / "Zdjęcia i mozaiki"
    run("build", home)
    moved = home.rename(tmp_path / "moved")
    run("use", moved)
    assert not list(elsewhere.iterdir())
    assert before == {p.name: p.stat().st_mtime_ns for p in (REPO / "data").glob("*")}
