"""Window themes, saved GUI choices and scheme palettes (no Tk needed)."""
import numpy as np
import pytest

from src.grout_preview import (PALETTES, layout_thumbnail, palette_names,
                               palette_swatch, scheme_image)
from src.themes import DEFAULT_THEME, THEMES, _draw_pattern, get_theme, thumbnail
from src.ui_prefs import DEFAULTS, load_prefs, save_prefs

SMALL = (240, 180)


def _luma(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def _contrast(a, b):
    hi, lo = sorted((_luma(a), _luma(b)), reverse=True)
    return (hi + .05) / (lo + .05)


@pytest.mark.parametrize("name", list(THEMES))
def test_theme_text_is_readable(name):
    t = THEMES[name]
    assert _contrast(t.on_accent, t.accent) >= 4.5
    for ground in (t.selected, t.panel, t.base):
        assert _contrast("#dce4ee", ground) >= 4.5


@pytest.mark.parametrize("name", list(THEMES))
def test_pattern_is_visible_but_quiet(name):
    px = np.asarray(_draw_pattern(THEMES[name], (500, 400), (500, 400))).astype(int)
    assert px.std() > 0.5
    assert np.ptp(px.mean(axis=2)) <= 45          # text sits on top of it
    assert thumbnail(name).size == (240, 150)


def test_unknown_theme_falls_back():
    assert get_theme("nope") is THEMES[DEFAULT_THEME]


def test_defaults_name_existing_choices():
    assert DEFAULTS["theme"] in THEMES
    assert DEFAULTS["palette"] in PALETTES


def test_prefs_round_trip_and_survive_damage(tmp_path):
    path = tmp_path / "sub" / "prefs.json"
    assert load_prefs(path) == DEFAULTS
    prefs = {**DEFAULTS, "theme": "circuit", "colour_groups": True}
    save_prefs(prefs, path)
    assert load_prefs(path) == prefs
    path.write_text('{"theme": 5, "palette": "pastel", "junk": 1}', encoding="utf-8")
    assert load_prefs(path) == {**DEFAULTS, "palette": "pastel"}
    for damaged in ("{broken", "[1]"):
        path.write_text(damaged, encoding="utf-8")
        assert load_prefs(path) == DEFAULTS


def test_palettes_change_the_scheme():
    seen = {scheme_image("cairo", size=SMALL, palette=p).tobytes()
            for p in palette_names()}
    assert len(seen) == len(palette_names())
    assert palette_swatch("ocean").size == (56, 18)
    with pytest.raises(ValueError):
        scheme_image("cairo", size=SMALL, palette="nope")


def test_group_colouring_follows_the_layout():
    def scheme(**kw):
        return scheme_image("cairo", 0.25, size=SMALL, **kw).tobytes()
    plain = scheme()
    one, two = (scheme(colour_groups=True, layout=n) for n in (1, 2))
    assert len({plain, one, two}) == 3
    assert scheme(layout=1) == plain              # layout alone changes nothing


def test_layout_thumbnails_differ():
    thumbs = {layout_thumbnail("hexagon", n).tobytes() for n in (0, 1, 2, 3)}
    assert len(thumbs) == 4


def test_defaults_are_not_shared_between_loads(tmp_path):
    load_prefs(tmp_path / "none.json")["layouts"]["square"] = 2
    assert load_prefs(tmp_path / "none.json")["layouts"] == {}
