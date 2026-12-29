"""Random glyph sheet shown when a font group is ticked in the Symbol tab."""
from pathlib import Path

import numpy as np
import pytest

from src.font_groups import FONT_GROUPS, get_font_group
from src.glyph_preview import _glyphs_by_font, glyph_sheet

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"


def _library():
    """A tiny hand-made library from whichever listed fonts are on disk."""
    lib = []
    for group in ("D_latin_clean", "F_handwriting"):
        found = [f for f in FONT_GROUPS[group] if (FONTS / f).exists()][:2]
        if not found:
            pytest.skip("fonts not available")
        lib += [{"char": ch, "font": str(FONTS / f)} for f in found for ch in "ABgx7"]
    return lib


def test_only_requested_groups_are_sampled():
    by_font = _glyphs_by_font(_library(), ["F_handwriting"])
    assert list(by_font) == ["F_handwriting"]
    assert all(get_font_group(Path(p).name) == "F_handwriting"
               for p in by_font["F_handwriting"])


def test_sheet_is_random_unless_seeded():
    lib, groups = _library(), ["D_latin_clean"]
    a, b, c = (np.asarray(glyph_sheet(lib, groups, seed=s)) for s in (1, 1, 2))
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_every_group_band_has_glyphs_in_the_mode_colours():
    lib, groups = _library(), ["D_latin_clean", "F_handwriting"]
    for mode, paper in (("black_on_white", 255), ("white_on_black", 0)):
        img = np.asarray(glyph_sheet(lib, groups, mode, seed=3))
        for half in (img[30:300], img[330:]):
            assert (half[0:2] == paper).all()
            assert (half == 255 - paper).all(axis=2).any()


def test_a_group_missing_from_the_index_does_not_break_the_others():
    glyph_sheet(_library(), ["A_cjk", "D_latin_clean"])


@pytest.mark.parametrize("groups", [[], ["A_cjk"]])
def test_nothing_to_show_is_an_error(groups):
    with pytest.raises(ValueError):
        glyph_sheet(_library(), groups)
