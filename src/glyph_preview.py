"""
src/glyph_preview.py
--------------------
Random glyph sampler for the Symbol Mosaic tab.

``glyph_sheet`` draws random characters from the chosen font groups, one
labelled band per group, so a group can be judged before any photo is rendered.
It samples the library ``TypoEngine`` has already filtered: every glyph it shows
is one the mosaic can really use.
"""
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .font_groups import GROUP_LABELS, get_font_group

SHEET_SIZE = (720, 600)
_LABEL_H = 24
_CELL = 60                   # glyph cell edge in px (smaller with many groups)
_FILL = 0.80                 # largest share of a cell a glyph may take


@lru_cache(maxsize=512)
def _font(path: str, size: int):
    return ImageFont.truetype(path, size)


def _glyphs_by_font(library, groups):
    """``{group: {font path: [characters]}}`` for the requested groups."""
    out: dict = {g: {} for g in groups}
    group_of: dict = {}
    for item in library:
        path = item["font"]
        if path not in group_of:
            group_of[path] = get_font_group(Path(path).name)
        if group_of[path] in out:
            out[group_of[path]].setdefault(path, []).append(item["char"])
    return out


def _draw_glyph(draw, char, path, cx, cy, cell, ink):
    """Draw one glyph centred on ``(cx, cy)``, shrunk if it would overflow."""
    size = max(8, round(cell * 0.66))
    box = _font(path, size).getbbox(char)
    extent = max(box[2] - box[0], box[3] - box[1])
    if extent > cell * _FILL:
        size = max(4, int(size * cell * _FILL / extent))
        box = _font(path, size).getbbox(char)
    draw.text((cx - (box[0] + box[2]) / 2, cy - (box[1] + box[3]) / 2), char,
              font=_font(path, size), fill=ink)


def glyph_sheet(library, groups, mode: str = "black_on_white",
                size: tuple = SHEET_SIZE, seed: int | None = None) -> Image.Image:
    """Return a sheet of random glyphs from ``groups`` in the mosaic's colours.

    ``library`` -- ``TypoEngine.library`` items (``char`` + ``font``). Every
    glyph is equally likely, as in the engine, so the mix of scripts on the sheet
    is the mix the mosaic draws from. A new sample every call unless ``seed`` is set.
    """
    groups = list(groups)
    if not groups:
        raise ValueError("no font group selected")
    glyphs = _glyphs_by_font(library, groups)
    if not any(glyphs.values()):
        raise ValueError("no glyphs for these groups - load or update the font index")

    rng = random.Random(seed)
    paper, ink = (255, 255, 255), (0, 0, 0)
    if mode == "white_on_black":
        paper, ink = ink, paper
    width, height = size
    img = Image.new("RGB", size, paper)
    draw = ImageDraw.Draw(img)
    label_font = ImageFont.load_default(14)

    band = height / len(groups)
    for i, group in enumerate(groups):
        top = i * band
        draw.rectangle([0, top, width, top + _LABEL_H - 3], fill=(107, 47, 158))
        fonts = glyphs[group]
        label = GROUP_LABELS.get(group, group)
        note = f"{len(fonts)} fonts" if fonts else "not in the font index"
        draw.text((8, top + 2), f"{label}  -  {note}", font=label_font,
                  fill=(255, 255, 255))
        if not fonts:
            continue
        room = band - _LABEL_H
        rows = max(1, int(room // _CELL))
        cell_h = room / rows
        cols = max(1, int(width // min(cell_h, _CELL * 1.1)))
        cell_w = width / cols
        pool = [(path, char) for path in sorted(fonts) for char in fonts[path]]
        for r in range(rows):
            for c in range(cols):
                path, char = rng.choice(pool)
                _draw_glyph(draw, char, path,
                            (c + 0.5) * cell_w, top + _LABEL_H + (r + 0.5) * cell_h,
                            min(cell_w, cell_h), ink)
    return img
