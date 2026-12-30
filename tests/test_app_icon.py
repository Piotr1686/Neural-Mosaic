"""Window icon and artwork (no Tk needed)."""
import numpy as np
import pytest
from PIL import Image

from src import app_icon
from src.app_icon import ICON_FILE, LOGO_FILE, NEON_FILE, load_art, set_window_icon


def test_icon_has_every_windows_size():
    with Image.open(ICON_FILE) as icon:
        assert {16, 20, 24, 32, 40, 48, 64, 128, 256} == {
            w for w, _ in icon.ico.sizes()}


def test_small_icon_is_its_own_drawing():
    """A shrunk big icon turns the tiles into a gradient."""
    with Image.open(ICON_FILE) as icon:
        small = np.asarray(icon.ico.getimage((32, 32)).convert("RGB"), float)
        big = icon.ico.getimage((256, 256)).convert("RGB")
    shrunk = np.asarray(big.resize((32, 32), Image.LANCZOS), float)
    assert np.abs(small - shrunk).mean() > 5


@pytest.mark.parametrize("path", [LOGO_FILE, NEON_FILE])
def test_artwork_has_a_transparent_background(path):
    art = load_art(path)
    assert art.mode == "RGBA"
    assert art.getpixel((0, 0))[3] == 0
    assert art.getchannel("A").getextrema()[1] > 150


def test_missing_files_do_not_stop_the_program(tmp_path, monkeypatch):
    assert load_art(tmp_path / "none.png") is None
    monkeypatch.setattr(app_icon, "ICON_FILE", tmp_path / "none.ico")
    set_window_icon(None)       # returns before touching the window
