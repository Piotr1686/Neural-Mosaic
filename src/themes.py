"""
src/themes.py
-------------
Window themes: grey backgrounds patterned with the project's spectre tiling.

Holds colours and draws images only (no Tk), so it can be tested on its own.
``src/theme_apply.py`` puts a theme on the widgets.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from .spectre_tiling import generate_spectre_tiling

PATTERN_SIZE = (2560, 2200)     # larger than the window; containers show a part
_SS = 2
_BASE_WINDOW = (1300, 900)      # the "rising" theme reaches full strength here


@dataclass(frozen=True)
class Theme:
    label: str
    pattern: str
    base: str        # window background
    panel: str       # controls and boxes on it
    accent: str      # main actions and the selected option
    tile_px: int     # size of one spectre in the pattern

    border: str = "#565b63"
    hover: str = "#50545b"
    on_accent: str = "#15171a"
    danger: str = "#8a2a2a"

    @property
    def selected(self) -> str:
        """Darker accent for selected segments, whose text stays light."""
        return "#%02x%02x%02x" % tuple(int(c * .56) for c in _rgb(self.accent))

    @property
    def accent_hover(self) -> str:
        return "#%02x%02x%02x" % tuple(
            min(255, c + 22) for c in _rgb(self.accent))


def _rgb(hex_colour: str) -> tuple:
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


THEMES = {
    "shades":   Theme("Shades", "shades", "#2b2d31", "#35383d", "#5b8def", 74),
    "outline":  Theme("Outline", "outline", "#25272b", "#303338", "#3fa7a0", 96),
    "embossed": Theme("Embossed", "embossed", "#33363b", "#3d4147", "#6c8ebf", 84),
    "rising":   Theme("Rising", "rising", "#1f2124", "#2b2e33", "#c98b3c", 60),
    "circuit":  Theme("Circuit", "circuit", "#282b30", "#33373d", "#4cc2d6", 110),
}
DEFAULT_THEME = "embossed"


def theme_names() -> list:
    return list(THEMES)


def get_theme(name: str) -> Theme:
    """The named theme, or the default one for an unknown name."""
    return THEMES.get(name, THEMES[DEFAULT_THEME])


@lru_cache(maxsize=1)
def pattern_image(name: str, size: tuple = PATTERN_SIZE) -> Image.Image:
    """The theme's background. Low contrast on purpose: text sits on top."""
    return _draw_pattern(get_theme(name), size, _BASE_WINDOW)


def _draw_pattern(theme: Theme, size: tuple, window: tuple) -> Image.Image:
    width, height = size
    base = _rgb(theme.base)

    def shade(v):
        return tuple(int(max(0, min(255, c + v))) for c in base)

    img = Image.new("RGB", (width * _SS, height * _SS), base)
    draw = ImageDraw.Draw(img)
    for i, tile in enumerate(generate_spectre_tiling(width, height, theme.tile_px)):
        poly = [(x * _SS, y * _SS) for x, y in tile.points]
        ring = poly + [poly[0]]
        tone = ((i * 2654435761) >> 7) % 5
        if theme.pattern == "shades":
            draw.polygon(poly, fill=shade((-5, -2, 1, 4, 7)[tone]))
        elif theme.pattern == "outline":
            draw.line(ring, fill=shade(15), width=2)
        elif theme.pattern == "embossed":
            draw.polygon(poly, fill=shade((-1, 0, 1, 2, 0)[tone]))
            for a, b in zip(ring, ring[1:]):
                lit = (b[1] - a[1]) - (b[0] - a[0]) > 0
                draw.line([a, b], fill=shade(13 if lit else -13), width=4)
        elif theme.pattern == "rising":
            cx, cy = np.mean(tile.points, axis=0)
            f = min(1.0, max(0.0, cx / window[0] * .5 + cy / window[1] * .8 - .15))
            draw.polygon(poly, fill=shade((-6, -2, 3, 8, 13)[tone] * f))
            draw.line(ring, fill=shade(16 * f), width=2)
        elif theme.pattern == "circuit":
            if tone == 0:
                draw.polygon(poly, fill=shade(7))
            draw.line(ring, fill=shade(9), width=2)
            for x, y in poly[::5]:
                draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=shade(26))
        else:
            raise ValueError(f"unknown pattern {theme.pattern!r}")
    return img.resize(size, Image.Resampling.BOX)


def thumbnail(name: str, size: tuple = (240, 150)) -> Image.Image:
    """A miniature window in the theme's colours, for the picker."""
    theme = get_theme(name)
    img = _draw_pattern(theme, size, size)
    draw = ImageDraw.Draw(img)
    w, h = size
    draw.rounded_rectangle([10, 10, w * .28, h - 10], 5, fill=theme.panel)
    for i in range(3):
        draw.rounded_rectangle([18, 22 + i * 20, w * .28 - 8, 34 + i * 20], 3,
                               fill=theme.accent if i == 0 else theme.border)
    draw.rounded_rectangle([w * .34, h - 34, w - 12, h - 12], 5, fill=theme.accent)
    return img
