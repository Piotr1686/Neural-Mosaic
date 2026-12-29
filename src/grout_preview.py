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

import cv2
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

# Fill colours of the scheme. They only help to tell the tiles apart and never
# reach a mosaic. Each set mixes light and dark tones, so neighbours contrast.
_PALETTES_HEX = {
    "sunset":   "1f4e79 f2a541 2a9d8f e76f51 8ecae6 6d597a f4e3b2 3d5a40",
    "poster":   "14213d fca311 e5e5e5 3a6ea5 9b2226 94d2bd 5f5f6e 6a994e",
    "graphite": "22252b f1f1ef 5b6069 c4c7cc 3b3f47 a0a5ad 787e88 dfe1e4",
    "ocean":    "0b3c5d 9fd8e8 1d7a8c e3f4f1 145374 5fb7b9 2c4a6e f2c14e",
    "pastel":   "f7c8c4 5c7ea8 f5e2a8 7d5f94 a9d6b8 c96f6b b9d0ec 4f8a78",
}
PALETTES = {name: [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
                   for c in colours.split()]
            for name, colours in _PALETTES_HEX.items()}
DEFAULT_PALETTE = "ocean"
_GROUP_SHADES = (0.74, 0.88, 1.0, 1.12, 1.24)   # groups inside one super-group


def view_zoom(tile_scale: float) -> float:
    """Scheme zoom for a tile-size multiplier (interpolated between steps)."""
    steps, zooms = zip(*_VIEW_ZOOM)
    return float(np.interp(tile_scale, steps, zooms))


@lru_cache(maxsize=1)
def _geometry_engine() -> SmartEngine:
    """An engine that only knows tile geometry (no index, no tile library)."""
    return SmartEngine.__new__(SmartEngine)


def palette_names() -> list:
    """Ordered palette names (single source of truth for the GUI swatches)."""
    return list(PALETTES)


def _palette(name: str) -> list:
    if name not in PALETTES:
        raise ValueError(f"unknown palette {name!r}; choices: {palette_names()}")
    return PALETTES[name]


def _pick_colours(cells, units, n_colours):
    """A colour index per unit, avoiding units that share a vertex.

    ``units[i]`` is the id of what cell ``i`` belongs to: the cell itself, its
    group or its super-group.
    """
    # Many points of a fractal outline round to the same pixel: keep one of each.
    corners: dict = {}
    for (poly, _, _), unit in zip(cells, units):
        px = np.rint(np.asarray(poly, float)).astype(np.int64)
        px = px[np.r_[True, (px[1:] != px[:-1]).any(1)]]
        corners.setdefault(unit, set()).update(map(tuple, px.tolist()))
    at_vertex: dict = {}
    picks = {}
    for i, (unit, keys) in enumerate(corners.items()):
        taken = set()
        for k in keys:
            taken |= at_vertex.get(k, set())
        start = (i * 5) % n_colours
        order = [(start + j) % n_colours for j in range(n_colours)]
        pick = next((c for c in order if c not in taken), start)
        for k in keys:
            at_vertex.setdefault(k, set()).add(pick)
        picks[unit] = pick
    return picks


def _cell_colours(cells, palette=DEFAULT_PALETTE):
    """One palette colour per cell, avoiding cells that share a vertex."""
    colours = _palette(palette)
    picks = _pick_colours(cells, range(len(cells)), len(colours))
    return [colours[picks[i]] for i in range(len(cells))]


def _group_colours(cells, palette=DEFAULT_PALETTE):
    """Colour = super-group, shade of it = tile group."""
    colours = _palette(palette)
    supers = [g3 for _, _, g3 in cells]
    groups = [(g3, g2) for _, g2, g3 in cells]
    hue = _pick_colours(cells, supers, len(colours))
    tone = _pick_colours(cells, groups, len(_GROUP_SHADES))
    return [tuple(min(255, int(c * _GROUP_SHADES[tone[g]])) for c in colours[hue[s]])
            for s, g in zip(supers, groups)]


def _grouped_cells(shape_mode, width, height, base_s, layout):
    """The shape's cells as ``(poly, g2, g3)`` under one of its group layouts."""
    polys, g2, g3 = _geometry_engine()._group_cells(
        shape_mode, width, height, base_s, layout)
    return list(zip(polys, g2.tolist(), g3.tolist()))


@lru_cache(maxsize=8)
def _tiles_layer(shape_mode: str, tile_scale: float, gap: bool,
                 size: tuple, palette: str = DEFAULT_PALETTE,
                 colour_groups: bool = False,
                 layout: int | None = None) -> Image.Image:
    """The flat-coloured tiling without grout (cached: restyling reuses it)."""
    width, height = size
    base_s = SmartEngine._base_tile_px(tile_scale)
    if colour_groups:
        cells = _grouped_cells(shape_mode, width, height, base_s, layout)
        fills = _group_colours(cells, palette)
    else:
        cells = _geometry_engine()._grout_cells(shape_mode, width, height, base_s)
        if cells is None:
            raise ValueError(f"no geometry for shape {shape_mode!r}")
        fills = _cell_colours(cells, palette)

    img = Image.new("RGB", (width * _SS, height * _SS), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for (poly, _, _), colour in zip(cells, fills):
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
                 size: tuple = SCHEME_SIZE, palette: str = DEFAULT_PALETTE,
                 colour_groups: bool = False,
                 layout: int | None = None) -> Image.Image:
    """Return the tiling scheme of *shape_mode* with the given borders.

    ``colour_groups`` colours super-groups and groups instead of single tiles.
    ``layout`` is the group layout (None = the shape's default); it matters only
    for group colours and for borders of level 2 and 3.
    """
    tiles = _tiles_layer(shape_mode, tile_scale, border_mode, size, palette,
                         colour_groups, layout if colour_groups else None)
    if grout_preset is None:
        return tiles.copy()
    return _geometry_engine().overlay_grout(
        tiles, shape_mode, tile_scale, grout_preset, level=grout_level,
        style=grout_style, color=grout_color, layout=layout)


_THUMB_TILE = 20             # px per tile edge while a thumbnail is computed
_THUMB_WORK = (560, 420)


@lru_cache(maxsize=64)
def layout_thumbnail(shape_mode: str, layout: int, palette: str = DEFAULT_PALETTE,
                     size: tuple = (140, 105)) -> Image.Image:
    """Miniature of a group layout: coloured super-groups with both outlines."""
    width, height = _THUMB_WORK
    cells = _grouped_cells(shape_mode, width, height, _THUMB_TILE, layout)
    fills = np.array(_group_colours(cells, palette), np.uint8)
    label = np.zeros((height, width), np.int32)
    for i, (poly, _, _) in enumerate(cells):
        cv2.fillPoly(label, [np.rint(np.array(poly) * 16).astype(np.int32)], i,
                     shift=4)
    rgb = fills[label]
    for ids, thick in ((np.array([g2 for _, g2, _ in cells]), 3),
                       (np.array([g3 for _, _, g3 in cells]), 7)):
        ids = ids[label]
        seam = np.zeros(label.shape, np.uint8)
        seam[:, 1:] |= ids[:, 1:] != ids[:, :-1]
        seam[1:] |= ids[1:] != ids[:-1]
        rgb[cv2.dilate(seam, np.ones((thick, thick), np.uint8)) > 0] = (16, 17, 20)
    return Image.fromarray(rgb).resize(size, Image.Resampling.LANCZOS)


def palette_swatch(palette: str, size: tuple = (56, 18)) -> Image.Image:
    """Stripes of the palette's colours, for the picker."""
    colours = _palette(palette)
    row = Image.new("RGB", (len(colours), 1))
    row.putdata(colours)
    return row.resize(size, Image.Resampling.NEAREST)
