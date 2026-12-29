"""
src/grout_preview.py
--------------------
Tile-border previews that need no photo render.

``scheme_image`` draws a shape's real tiling (the engine's own geometry) as flat
coloured tiles with the chosen borders on top. It needs no tile index, so the
GUI can show it as soon as a shape is picked. Borders are drawn by the same
``SmartEngine.overlay_grout`` pass a render uses, so what it shows is what the
mosaic gets.
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from .engine_smart import SmartEngine

SCHEME_SIZE = (720, 600)
_SS = 2                      # supersampling for anti-aliased cell fills
# Zoom of the scheme per tile-size multiplier. 1.0 is the base view; small tiles
# zoom out further than their real size so whole super-groups fit in the frame
# (at a plain 0.5 the 720 px scheme holds under two 9x9 super-groups).
_VIEW_ZOOM = ((0.5, 0.25), (0.75, 0.5), (1.0, 1.0), (1.75, 1.75), (2.0, 2.0))
_GAP_SHRINK = 0.94           # same factor as the render's "Gap (uniform)"

# Muted mid tones: both black and white borders stay visible on them.
_PALETTE = [
    (112, 138, 160), (158, 138, 112), (122, 150, 122), (156, 118, 128),
    (132, 126, 162), (102, 148, 150), (164, 150, 104), (140, 140, 140),
]


def view_zoom(tile_scale: float) -> float:
    """Scheme zoom for a tile-size multiplier (interpolated between steps)."""
    steps, zooms = zip(*_VIEW_ZOOM)
    return float(np.interp(tile_scale, steps, zooms))


@lru_cache(maxsize=1)
def _geometry_engine() -> SmartEngine:
    """An engine that only knows tile geometry (no index, no tile library)."""
    return SmartEngine.__new__(SmartEngine)


def _cell_colours(cells):
    """One palette colour per cell, avoiding cells that share a vertex."""
    at_vertex: dict = {}
    colours = []
    for i, (poly, _, _) in enumerate(cells):
        keys = [(round(x), round(y)) for x, y in poly]
        taken = set()
        for k in keys:
            taken |= at_vertex.get(k, set())
        start = (i * 5) % len(_PALETTE)
        order = [(start + j) % len(_PALETTE) for j in range(len(_PALETTE))]
        pick = next((c for c in order if c not in taken), start)
        for k in keys:
            at_vertex.setdefault(k, set()).add(pick)
        colours.append(_PALETTE[pick])
    return colours


@lru_cache(maxsize=8)
def _tiles_layer(shape_mode: str, tile_scale: float, gap: bool,
                 size: tuple) -> Image.Image:
    """The flat-coloured tiling without grout (cached: restyling reuses it)."""
    engine = _geometry_engine()
    width, height = size
    base_s = SmartEngine._base_tile_px(tile_scale)
    cells = engine._grout_cells(shape_mode, width, height, base_s)
    if cells is None:
        raise ValueError(f"no geometry for shape {shape_mode!r}")

    img = Image.new("RGB", (width * _SS, height * _SS), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for (poly, _, _), colour in zip(cells, _cell_colours(cells)):
        if gap:
            cx = sum(x for x, _ in poly) / len(poly)
            cy = sum(y for _, y in poly) / len(poly)
            poly = [(cx + (x - cx) * _GAP_SHRINK, cy + (y - cy) * _GAP_SHRINK)
                    for x, y in poly]
        draw.polygon([(x * _SS, y * _SS) for x, y in poly], fill=colour)
    return img.resize(size, Image.Resampling.BOX)


def scheme_image(shape_mode: str, tile_scale: float = 1.0,
                 border_mode: bool = False, grout_preset: str | None = None,
                 grout_level: int = 1, grout_style: str = "solid",
                 grout_color: str = "black",
                 size: tuple = SCHEME_SIZE) -> Image.Image:
    """Return the tiling scheme of *shape_mode* with the given borders."""
    tiles = _tiles_layer(shape_mode, tile_scale, border_mode, size)
    if grout_preset is None:
        return tiles.copy()
    return _geometry_engine().overlay_grout(
        tiles, shape_mode, tile_scale, grout_preset, level=grout_level,
        style=grout_style, color=grout_color)
