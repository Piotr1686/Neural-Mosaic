"""
src/tools/make_readme_images.py
-------------------------------
Pictures for the README, all from one photo, with no words in them (the README
exists in several languages; captions belong to the text).

Needs finished mosaics in one folder: ``<shape>_<res>.jpg`` and
``typo_<group>.png``. Everything is re-encoded, so no metadata (such as the
place where the photo was taken) gets into the pictures.

Usage:
    python -m src.tools.make_readme_images SOURCE_PHOTO MOSAIC_DIR
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.engine_smart import shape_names
from src.grout_preview import scheme_image

Image.MAX_IMAGE_PIXELS = None       # 16K mosaics are ours, not a bomb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "readme"
FONT = ROOT / "assets" / "fonts" / "IBMPlexMono-SemiBold.ttf"
BG = (30, 33, 40)
RIM = (245, 245, 245)
ACCENT = (255, 214, 64)
AA = 4

# shape, resolution, looked-at point (fractions of the picture)
GALLERY = [
    ("square", "8K", (.46, .53)), ("hexagon", "8K", (.62, .40)),
    ("kites", "8K", (.68, .44)), ("penrose", "8K", (.56, .60)),
    ("girih", "8K", (.29, .47)), ("sunflower_grande", "8K", (.40, .42)),
    ("voronoi", "8K", (.17, .72)), ("puzzle_classic", "8K", (.62, .30)),
]


def _fit(img, width, height):
    """Scale and centre-crop to exactly width x height."""
    scale = max(width / img.width, height / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)),
                     Image.Resampling.LANCZOS)
    x, y = (img.width - width) // 2, (img.height - height) // 2
    return img.crop((x, y, x + width, y + height))


def loupe(mosaic, width, height, look, look_px, lens, centre):
    """The whole mosaic with a round magnifying glass.

    *look* is the point it looks at, *look_px* the diameter of that spot in
    mosaic pixels, *lens* the diameter of the glass and *centre* its place.
    """
    scale = max(width / mosaic.width, height / mosaic.height)
    dx = (mosaic.width * scale - width) / 2
    dy = (mosaic.height * scale - height) / 2
    mx, my = look[0] * mosaic.width, look[1] * mosaic.height
    sx, sy = mx * scale - dx, my * scale - dy
    spot = look_px * scale / 2
    cx, cy, radius = centre[0] * width, centre[1] * height, lens / 2
    base = _fit(mosaic, width, height).convert("RGB")

    size = (width * AA, height * AA)
    lines, inside = Image.new("L", size), Image.new("L", size)
    draw = ImageDraw.Draw(lines)

    # Outer tangents of the two circles.
    vx, vy = cx - sx, cy - sy
    dist = (vx * vx + vy * vy) ** .5
    cos = (radius - spot) / dist
    sin = (1 - cos * cos) ** .5
    ux, uy = vx / dist, vy / dist
    for side in (1, -1):
        nx = -ux * cos - side * uy * sin
        ny = -uy * cos + side * ux * sin
        draw.line([((sx - nx * spot) * AA, (sy - ny * spot) * AA),
                   ((cx - nx * radius) * AA, (cy - ny * radius) * AA)],
                  fill=170, width=2 * AA)
    small = Image.Resampling.BOX
    base.paste(RIM, mask=lines.resize((width, height), small))

    ring = Image.new("L", size)
    ImageDraw.Draw(ring).ellipse(
        [(sx - spot) * AA, (sy - spot) * AA, (sx + spot) * AA, (sy + spot) * AA],
        outline=255, width=3 * AA)
    base.paste(ACCENT, mask=ring.resize((width, height), small))

    half = look_px / 2
    glass = mosaic.crop((round(mx - half), round(my - half),
                         round(mx + half), round(my + half)))
    glass = glass.convert("RGB").resize((lens, lens), Image.Resampling.LANCZOS)
    rim = 6
    rim_mask = Image.new("L", size)
    box = [(cx - radius) * AA, (cy - radius) * AA,
           (cx + radius) * AA, (cy + radius) * AA]
    ImageDraw.Draw(rim_mask).ellipse(
        [box[0] - rim * AA, box[1] - rim * AA, box[2] + rim * AA,
         box[3] + rim * AA], fill=255)
    base.paste(RIM, mask=rim_mask.resize((width, height), small))
    ImageDraw.Draw(inside).ellipse(box, fill=255)
    layer = Image.new("RGB", (width, height))
    layer.paste(glass, (round(cx - radius), round(cy - radius)))
    base.paste(layer, mask=inside.resize((width, height), small))
    return base


def shapes_board(path, cols=7, cell=(220, 165), label=30, gap=12):
    """All tilings with their names, coloured like in the program."""
    names = shape_names()
    rows = -(-len(names) // cols)
    board = Image.new("RGB", (cols * (cell[0] + gap) + gap,
                              rows * (cell[1] + label + gap) + gap), BG)
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype(str(FONT), 15)
    for i, name in enumerate(names):
        x = gap + i % cols * (cell[0] + gap)
        y = gap + i // cols * (cell[1] + label + gap)
        img = scheme_image(name, 1.0, grout_preset="thin", palette="ocean")
        board.paste(_fit(img.convert("RGB"), *cell), (x, y))
        draw.text((x + cell[0] / 2, y + cell[1] + label / 2), name, font=font,
                  fill=(235, 238, 242), anchor="mm")
    board.save(path, optimize=True)


def _grid(images, cols, cell, gap=12):
    rows = -(-len(images) // cols)
    sheet = Image.new("RGB", (cols * (cell[0] + gap) + gap,
                              rows * (cell[1] + gap) + gap), BG)
    for i, img in enumerate(images):
        sheet.paste(_fit(img.convert("RGB"), *cell),
                    (gap + i % cols * (cell[0] + gap),
                     gap + i // cols * (cell[1] + gap)))
    return sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("source", type=Path)
    parser.add_argument("mosaics", type=Path)
    parser.add_argument("--only", nargs="*", default=None,
                        choices=["hero", "steps", "gallery", "typo", "shapes"])
    args = parser.parse_args()
    parts = args.only or ["hero", "steps", "gallery", "typo", "shapes"]
    OUT.mkdir(parents=True, exist_ok=True)

    def save(img, name, quality=88):
        img.save(OUT / name, quality=quality, optimize=True, progressive=True)
        print("OK", name, img.size)

    spectre = args.mosaics / "spectre_kaligrafia_16K.jpg"
    if "hero" in parts:
        img = Image.open(spectre)
        save(loupe(img, 1600, 900, (.215, .815), 500, 480, (.80, .67)), "hero.jpg")
        full = _fit(img, 640, 360)
        save(full, "spectre_far.jpg")
        for name, px, x, y in (("spectre_near.jpg", 3800, .40, .42),
                               ("spectre_tiles.jpg", 760, .46, .50)):
            cx, cy = x * img.width, y * img.height
            h = px * 9 / 16
            save(img.crop((round(cx - px / 2), round(cy - h / 2),
                           round(cx + px / 2), round(cy + h / 2)))
                 .resize((640, 360), Image.Resampling.LANCZOS), name)
    if "steps" in parts:
        photo = Image.open(args.source).convert("RGB")
        save(_fit(photo, 640, 360), "step_photo.jpg")
        save(_fit(Image.open(args.mosaics / "library.jpg"), 640, 360),
             "step_library.jpg")
        save(loupe(Image.open(args.mosaics / "square_8K.jpg"), 640, 360,
                   (.46, .53), 380, 210, (.80, .66)), "step_mosaic.jpg")
    if "gallery" in parts:
        for shape, res, look in GALLERY:
            img = Image.open(args.mosaics / f"{shape}_{res}.jpg")
            save(loupe(img, 960, 540, look, 460, 250, (.84, .72)),
                 f"mosaic_{shape}.jpg")
    if "typo" in parts:
        images = []
        for group in ("B_ancient", "C_symbols", "F_handwriting"):
            img = Image.open(args.mosaics / f"typo_{group}.png").convert("RGB")
            cx, cy = .33 * img.width, .40 * img.height
            images += [img, img.crop((round(cx - 320), round(cy - 180),
                                      round(cx + 320), round(cy + 180)))]
        save(_grid(images, 2, (560, 315)), "symbols.jpg")
    if "shapes" in parts:
        shapes_board(OUT / "shapes.png")
        print("OK shapes.png")


if __name__ == "__main__":
    main()
