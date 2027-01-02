"""Tests for src/engine_typo.py — character filtering and library sorting."""
import pickle
from unittest.mock import mock_open, patch

import pytest

from src.engine_typo import TypoEngine


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

#: A font that belongs to a Latin-family group (curated ASCII subset applies).
_LATIN_FONT = "NotoSans-Regular.ttf"
#: A font from an exotic group (keeps its own script, not the Latin filler).
_EXOTIC_FONT = "NotoSansEgyptianHieroglyphs-Regular.ttf"


def _make_lib(*chars, font="test.ttf"):
    """Build a minimal raw_lib list as produced by indexer_typo."""
    return [
        {"char": c, "norm_density": round(i * 0.1, 1), "font": font, "density": i * 25}
        for i, c in enumerate(chars)
    ]


def _load_engine(raw_lib):
    """Instantiate TypoEngine with a mocked index file."""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", mock_open()):
            with patch("pickle.load", return_value=raw_lib):
                return TypoEngine()


# ---------------------------------------------------------------------------
# ASCII filtering
# ---------------------------------------------------------------------------

class TestAsciiFilter:
    def test_uppercase_letters_accepted(self):
        engine = _load_engine(_make_lib("A", "Z", "M"))
        chars = [x["char"] for x in engine.library]
        assert "A" in chars
        assert "Z" in chars
        assert "M" in chars

    def test_lowercase_letters_accepted(self):
        engine = _load_engine(_make_lib("a", "z", "m"))
        chars = [x["char"] for x in engine.library]
        assert "a" in chars

    def test_digits_accepted(self):
        engine = _load_engine(_make_lib("0", "5", "9"))
        chars = [x["char"] for x in engine.library]
        assert "0" in chars
        assert "9" in chars

    def test_unsafe_ascii_rejected_for_latin_font(self):
        """For Latin-family fonts, chars outside the curated set are filtered out."""
        engine = _load_engine(_make_lib("@", "#", "~", "^", "&", "*", font=_LATIN_FONT))
        assert len(engine.library) == 0

    def test_mixed_accepted_and_rejected_for_latin_font(self):
        engine = _load_engine(_make_lib("A", "@", "B", "#", font=_LATIN_FONT))
        chars = [x["char"] for x in engine.library]
        assert "A" in chars
        assert "B" in chars
        assert "@" not in chars
        assert "#" not in chars


# ---------------------------------------------------------------------------
# CJK filtering
# ---------------------------------------------------------------------------

class TestCjkFilter:
    def test_chinese_hanzi_accepted(self):
        zhong = chr(0x4E2D)  # 中
        engine = _load_engine(_make_lib(zhong))
        assert len(engine.library) == 1
        assert engine.library[0]["char"] == zhong

    def test_hiragana_accepted(self):
        ha = chr(0x306F)  # は
        engine = _load_engine(_make_lib(ha))
        assert len(engine.library) == 1

    def test_katakana_accepted(self):
        ka = chr(0x30AB)  # カ
        engine = _load_engine(_make_lib(ka))
        assert len(engine.library) == 1

    def test_hangul_accepted(self):
        ga = chr(0xAC00)  # 가
        engine = _load_engine(_make_lib(ga))
        assert len(engine.library) == 1

    def test_non_ascii_rejected_for_latin_font(self):
        """For a Latin-family font, a non-ASCII glyph (Greek) is filtered out."""
        alpha = chr(0x03B1)  # α
        engine = _load_engine(_make_lib(alpha, font=_LATIN_FONT))
        assert len(engine.library) == 0


# ---------------------------------------------------------------------------
# Exotic-script filtering (ancient/symbol/other groups keep their own script)
# ---------------------------------------------------------------------------

class TestExoticFilter:
    def test_hieroglyph_accepted_for_ancient_font(self):
        """A glyph from an exotic-group font bypasses the ASCII subset filter."""
        glyph = chr(0x13000)  # Egyptian Hieroglyph A001
        engine = _load_engine(_make_lib(glyph, font=_EXOTIC_FONT))
        assert len(engine.library) == 1
        assert engine.library[0]["char"] == glyph

    def test_latin_filler_dropped_for_exotic_font(self):
        glyph = chr(0x13000)
        engine = _load_engine(_make_lib("B", "7", "@", chr(0xE9), glyph,
                                        font=_EXOTIC_FONT))
        assert [x["char"] for x in engine.library] == [glyph]

    def test_symbol_fonts_keep_signs_but_not_letters_or_digits(self):
        engine = _load_engine(_make_lib("B", "7", "+", chr(0x2192),
                                        font="NotoSansMath-Regular.ttf"))
        assert [x["char"] for x in engine.library] == ["+", chr(0x2192)]

    def test_ornament_font_keeps_its_letters(self):
        """Yarndings draws ornaments on A-Z and 0-9."""
        engine = _load_engine(_make_lib("B", "7", font="Yarndings20-Regular.ttf"))
        assert len(engine.library) == 2

    def test_font_outside_the_groups_is_not_filtered(self):
        engine = _load_engine(_make_lib("B", "@", chr(0xE9), font="MyOwnFont.ttf"))
        assert len(engine.library) == 3


# ---------------------------------------------------------------------------
# Library sorting and density metadata
# ---------------------------------------------------------------------------

class TestLibrarySorting:
    def test_library_sorted_ascending_by_norm_density(self):
        raw = [
            {"char": "A", "norm_density": 0.8, "font": "f.ttf", "density": 200},
            {"char": "i", "norm_density": 0.1, "font": "f.ttf", "density": 25},
            {"char": "0", "norm_density": 0.5, "font": "f.ttf", "density": 128},
        ]
        engine = _load_engine(raw)
        densities = [x["norm_density"] for x in engine.library]
        assert densities == sorted(densities)

    def test_densities_list_matches_library(self):
        engine = _load_engine(_make_lib("A", "i", "0"))
        assert len(engine.densities) == len(engine.library)
        for item, d in zip(engine.library, engine.densities):
            assert item["norm_density"] == d

    def test_min_max_density_attributes(self):
        raw = [
            {"char": "A", "norm_density": 0.2, "font": "f.ttf", "density": 50},
            {"char": "i", "norm_density": 0.9, "font": "f.ttf", "density": 230},
        ]
        engine = _load_engine(raw)
        assert engine.min_density == pytest.approx(0.2)
        assert engine.max_density == pytest.approx(0.9)


# ---------------------------------------------------------------------------
# Missing index — graceful fallback
# ---------------------------------------------------------------------------

class TestMissingIndex:
    def test_empty_library_when_index_missing(self):
        with patch("os.path.exists", return_value=False):
            engine = TypoEngine(index_path="nonexistent.pkl")
        assert engine.library == []

    def test_empty_densities_when_index_missing(self):
        with patch("os.path.exists", return_value=False):
            engine = TypoEngine(index_path="nonexistent.pkl")
        assert engine.densities == []


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["black_on_white", "white_on_black"])
def test_dark_stays_dark(mode):
    """The mosaic is a positive in both modes: both once came out inverted."""
    import numpy as np
    from PIL import Image

    raw = [{"char": c, "norm_density": d, "density": 0, "font": _LATIN_FONT}
           for c, d in (("W", 0.0), ("o", 0.5), (".", 1.0))]
    engine = _load_engine(raw)
    photo = Image.new("L", (400, 200), 0)
    photo.paste(255, (200, 0, 400, 200))
    out = engine._do_render(photo.convert("RGB"), 560, 280, 14, 22, mode, 1)
    grey = np.asarray(out.convert("L"), dtype=float)
    assert grey[:, :250].mean() + 10 < grey[:, 310:].mean()


@pytest.mark.parametrize("size,expected", [((352, 165), (1920, 900)),
                                           ((165, 352), (900, 1920))])
def test_preview_keeps_the_requested_short_edge(tmp_path, size, expected):
    """900 / 165 * 165 is just below 900 in floating point."""
    from PIL import Image

    raw = [{"char": c, "norm_density": d, "density": 0, "font": _LATIN_FONT}
           for c, d in (("W", 0.0), (".", 1.0))]
    engine = _load_engine(raw)
    source = tmp_path / "in.png"
    Image.new("RGB", size, "grey").save(source)
    assert engine.render_preview(source, short_edge=900).size == expected
