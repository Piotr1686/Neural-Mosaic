"""
src/tools/gen_app_icon.py
-------------------------
Draws the program's icon and artwork: a spectre tile built of small spectres.

Usage:
    python -m src.tools.gen_app_icon              # the files in use
    python -m src.tools.gen_app_icon --proposals  # all five looks, to compare

The first form writes ``assets/icon/`` (window icon, logo, neon outline) and
the web copies in ``docs/``. The second one writes ``assets/proposals/``.
"""
import argparse
import colorsys
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from ..spectre_tiling import SPECTRE_OUTLINE, generate_spectre_tiling

SIZE = 512
SS = 3
W = SIZE * SS
SMALL_SIZES = (64, 48, 32, 24, 16)
# Mirrored, so the single tile has the same handedness as the app's mosaics.
TILE = tuple((-x, y) for x, y in SPECTRE_OUTLINE)


# ==========================================
# GEOMETRY
# ==========================================
def fit(points, span, rotation=0.0, centre=(W / 2, W / 2)):
    """Rotate the points and scale them so the longer bbox side is ``span``."""
    a = math.radians(rotation)
    pts = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
           for x, y in points]
    xs, ys = zip(*pts)
    k = span / max(max(xs) - min(xs), max(ys) - min(ys))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return [((x - mx) * k + centre[0], (y - my) * k + centre[1]) for x, y in pts]


def signed_area(pts):
    return sum(a[0] * b[1] - b[0] * a[1]
               for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def inset(pts, d):
    """Move every edge inwards by ``d``; vertex i of the result matches vertex i."""
    s = 1.0 if signed_area(pts) > 0 else -1.0
    normals = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        normals.append((-dy / length * s, dx / length * s))
    out = []
    for i, p in enumerate(pts):
        n1, n2 = normals[i - 1], normals[i]
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((p[0] + (n1[0] + n2[0]) * k, p[1] + (n1[1] + n2[1]) * k))
    return out


# ==========================================
# DRAWING HELPERS
# ==========================================
def hsv(h, s, v):
    return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(
        h % 1.0, min(1, max(0, s)), min(1, max(0, v))))


def blank():
    return Image.new("RGBA", (W, W), (0, 0, 0, 0))


def mask_of(pts):
    m = Image.new("L", (W, W), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def ramp(stops, angle=60):
    """Linear gradient through the colours, in the direction ``angle``."""
    a = math.radians(angle)
    y, x = np.mgrid[0:W, 0:W] / (W - 1) - .5
    t = x * math.cos(a) + y * math.sin(a)
    t = (t - t.min()) / (t.max() - t.min())
    at = np.linspace(0, 1, len(stops))
    rgb = np.stack([np.interp(t, at, [c[i] for c in stops]) for i in range(3)], -1)
    return Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")


def paste(img, layer, mask):
    img.paste(layer, (0, 0), mask)


def badge(stops):
    """Rounded square background."""
    img = blank()
    m = Image.new("L", (W, W), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (W * .02, W * .02, W * .98, W * .98), radius=W * .21, fill=255)
    paste(img, ramp(stops, 70), m)
    return img, m


def facet_ring(draw, outer, inner, hue, sat, low, high):
    """Trapezoids between two outlines, lit from the upper left."""
    s = 1.0 if signed_area(outer) > 0 else -1.0
    n = len(outer)
    for i in range(n):
        a, b = outer[i], outer[(i + 1) % n]
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = (b[1] - a[1]) / length * s, -(b[0] - a[0]) / length * s
        light = (-nx * .55 - ny * .83 + 1) / 2
        x = (a[0] + b[0]) / 2 / W
        draw.polygon([a, b, inner[(i + 1) % n], inner[i]],
                     fill=hsv(hue + .20 * x, sat - .35 * light,
                              low + (high - low) * light) + (255,))


# ==========================================
# THE FIVE LOOKS
# ==========================================
def icon_gem():
    """Cut gemstone, teal to violet."""
    img = blank()
    p0 = fit(TILE, W * .96, ROTATION)
    unit = math.dist(p0[0], p0[1])
    p1, p2 = inset(p0, unit * .13), inset(p0, unit * .27)
    d = ImageDraw.Draw(img)
    facet_ring(d, p0, p1, .48, .95, .30, .95)
    facet_ring(d, p1, p2, .50, .85, .50, 1.0)
    paste(img, ramp([(120, 255, 236), (64, 150, 250), (134, 84, 240)], 50),
          mask_of(p2))
    shine = ramp([(255, 255, 255)] * 2)
    half = Image.new("L", (W, W), 0)
    ImageDraw.Draw(half).polygon([(0, 0), (W * .74, 0), (W * .22, W), (0, W)], fill=62)
    paste(img, shine, ImageChops.multiply(half, mask_of(p2)))
    return img


def icon_mosaic(tile_size=.125, seam=.0035, outline=.014):
    """Big spectre built of small spectres in sunset colours.

    All three values are fractions of the icon: small icons need fewer, bigger
    tiles, or the mosaic blurs into a plain gradient.
    """
    img = blank()
    big = fit(TILE, W * .96, ROTATION)
    layer = Image.new("RGBA", (W, W), (24, 22, 38, 255))
    d = ImageDraw.Draw(layer)
    stops = np.array([(255, 214, 92), (255, 138, 66), (232, 62, 108),
                      (124, 58, 200), (40, 110, 220)], float)
    for i, tile in enumerate(generate_spectre_tiling(W, W, W * tile_size)):
        pts = list(tile.points)
        cx = sum(p[0] for p in pts) / 14 / W
        cy = sum(p[1] for p in pts) / 14 / W
        t = min(1, max(0, (.35 * cx + .65 * cy - .18) / .64)) * (len(stops) - 1)
        k = min(int(t), len(stops) - 2)
        c = stops[k] + (stops[k + 1] - stops[k]) * (t - k)
        c = c * (.80, .92, 1.0, 1.10, 1.22)[((i * 2654435761) >> 7) % 5]
        d.polygon(inset(pts, W * seam),
                  fill=tuple(int(min(255, v)) for v in c) + (255,))
    paste(img, layer, mask_of(big))
    if outline:
        ImageDraw.Draw(img).line(big + big[:2], fill=(24, 22, 38, 255),
                                 width=int(W * outline), joint="curve")
    return img


def icon_spotlight():
    """One glowing tile among dark neighbours of a real tiling."""
    img, m = badge([(38, 42, 54), (16, 18, 26)])
    tiles = [list(t.points) for t in generate_spectre_tiling(W, W, W * .50)]

    def off_centre(p):
        return math.dist(bbox_centre(p), (W / 2, W / 2))

    def bbox_centre(p):
        xs, ys = zip(*p)
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    hero = min(tiles, key=off_centre)
    hx, hy = bbox_centre(hero)
    dx, dy = W / 2 - hx, W / 2 - hy
    layer = blank()
    d = ImageDraw.Draw(layer)
    for i, tile in enumerate(tiles):
        pts = inset([(x + dx, y + dy) for x, y in tile], W * .008)
        v = (.24, .30, .36, .42)[((i * 2654435761) >> 7) % 4]
        d.polygon(pts, fill=hsv(.62, .38, v) + (255,))
    paste(img, layer, ImageChops.multiply(m, layer.getchannel("A")))
    lit = [(x + dx, y + dy) for x, y in hero]
    glow = mask_of(lit).filter(ImageFilter.GaussianBlur(W * .05))
    paste(img, Image.new("RGBA", (W, W), (255, 170, 40, 255)),
          ImageChops.multiply(glow.point(lambda v: int(v * .8)), m))
    paste(img, ramp([(255, 240, 150), (255, 176, 44), (244, 96, 32)], 65),
          mask_of(inset(lit, W * .004)))
    return img


def icon_neon():
    """Neon tube outline on near-black."""
    img, m = badge([(30, 22, 58), (9, 9, 20)])
    pts = fit(TILE, W * .70, ROTATION)
    colour = ramp([(0, 240, 255), (120, 110, 255), (255, 50, 190)], 40)

    def stroke(width):
        s = Image.new("L", (W, W), 0)
        ImageDraw.Draw(s).line(pts + pts[:2], fill=255, width=int(W * width),
                               joint="curve")
        return s

    paste(img, colour, mask_of(pts).point(lambda v: int(v * .20)))
    for blur, gain in ((.055, .9), (.02, .9)):
        g = stroke(.06).filter(ImageFilter.GaussianBlur(W * blur))
        paste(img, colour, ImageChops.multiply(g.point(lambda v: int(v * gain)), m))
    paste(img, colour, stroke(.055))
    paste(img, Image.new("RGBA", (W, W), (255, 255, 255, 255)),
          stroke(.018).filter(ImageFilter.GaussianBlur(W * .003)))
    return img


def neon_outline():
    """The neon tube alone, without the badge: for the empty preview."""
    pts = fit(TILE, W * .80, ROTATION)
    colour = ramp([(0, 240, 255), (120, 110, 255), (255, 50, 190)], 40)

    def stroke(width):
        s = Image.new("L", (W, W), 0)
        ImageDraw.Draw(s).line(pts + pts[:2], fill=255, width=int(W * width),
                               joint="curve")
        return s

    alpha = stroke(.022)
    for blur, gain in ((.045, .55), (.014, .75)):
        g = stroke(.045).filter(ImageFilter.GaussianBlur(W * blur))
        alpha = ImageChops.lighter(alpha, g.point(lambda v: int(v * gain)))
    colour.putalpha(alpha.point(lambda v: int(v * .75)))    # dimmed
    return colour


def icon_block():
    """Thick ceramic tile seen slightly from above."""
    img = blank()
    depth = int(W * .11)
    top = fit(TILE, W * .90, ROTATION, (W / 2, W / 2 - depth / 2))
    side = Image.new("L", (W, W), 0)
    d = ImageDraw.Draw(side)
    for k in range(depth + 1):
        d.polygon([(x, y + k) for x, y in top], fill=255)
    paste(img, ramp([(150, 40, 40), (92, 18, 44)], 20), side)
    paste(img, ramp([(255, 226, 190), (255, 150, 110)], 60), mask_of(top))
    paste(img, ramp([(255, 150, 92), (242, 78, 78), (214, 44, 96)], 60),
          mask_of(inset(top, W * .022)))
    gloss = Image.new("L", (W, W), 0)
    ImageDraw.Draw(gloss).ellipse((-W * .35, -W * .75, W * 1.05, W * .42), fill=58)
    paste(img, Image.new("RGBA", (W, W), (255, 255, 255, 255)),
          ImageChops.multiply(gloss, mask_of(inset(top, W * .022))))
    return img


ROTATION = 225.0      # fills the square best and stands on two feet
LOOKS = {
    "gem": icon_gem,
    "mosaic": icon_mosaic,
    "spotlight": icon_spotlight,
    "neon": icon_neon,
    "block": icon_block,
}


# ==========================================
# OUTPUT
# ==========================================
def montage(icons):
    """Every look at 256 px, then at the small sizes on dark and light."""
    col, pad = 300, 22
    sheet = Image.new("RGB", (col * len(icons), 520), (43, 45, 49))
    d = ImageDraw.Draw(sheet)
    d.rectangle((0, 430, sheet.width, 520), fill=(238, 240, 243))
    font = ImageFont.load_default(24)
    for n, (name, icon) in enumerate(icons.items()):
        x0 = n * col
        d.text((x0 + pad, 14), f"{n + 1}. {name}", fill="white", font=font)
        big = icon.resize((256, 256), Image.LANCZOS)
        sheet.paste(big, (x0 + pad, 56), big)
        for mid in (380, 475):
            x = x0 + pad
            for size in SMALL_SIZES:
                small = icon.resize((size, size), Image.LANCZOS)
                sheet.paste(small, (x, mid - size // 2), small)
                x += size + 14
    return sheet


def save_ico(path, sizes):
    """Icon file with a separate drawing for the small sizes.

    BMP frames, because Tk may not read PNG ones.
    """
    drawings = {}
    frames = []
    for size in sizes:
        look = next(v for limit, v in ICO_LOOKS if size <= limit)
        if look not in drawings:
            drawings[look] = icon_mosaic(*look)
        frames.append(drawings[look].resize((size, size), Image.LANCZOS))
    frames.sort(key=lambda f: -f.width)
    frames[0].save(path, sizes=[f.size for f in frames],
                   append_images=frames[1:], bitmap_format="bmp")


# (largest icon size, (tile size, seam, outline)), all in fractions of the icon.
ICO_LOOKS = (
    (20, (.36, 0.0, 0.0)),
    (40, (.235, .008, 0.0)),
    (256, (.125, .0035, .014)),
)


def write_proposals(out):
    out.mkdir(parents=True, exist_ok=True)
    icons = {}
    for name, draw in LOOKS.items():
        icons[name] = draw().resize((SIZE, SIZE), Image.LANCZOS)
        icons[name].save(out / f"icon_{name}.png")
    montage(icons).save(out / "montage_icons.png")
    print(f"Saved {len(icons)} icons and montage_icons.png in {out}")


def write_assets(root):
    icon_dir, docs = root / "assets" / "icon", root / "docs"
    icon_dir.mkdir(parents=True, exist_ok=True)
    save_ico(icon_dir / "app.ico", (16, 20, 24, 32, 40, 48, 64, 128, 256))
    save_ico(docs / "favicon.ico", (16, 32, 48))
    logo = icon_mosaic()
    logo.resize((384, 384), Image.LANCZOS).save(icon_dir / "logo.png", optimize=True)
    logo.resize((180, 180), Image.LANCZOS).save(docs / "img" / "logo.png", optimize=True)
    neon_outline().resize((440, 440), Image.LANCZOS).save(
        icon_dir / "neon.png", optimize=True)
    print(f"Saved the icon and artwork in {icon_dir} and {docs}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--proposals", action="store_true",
                        help="draw the five looks instead of the files in use")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.proposals:
        write_proposals(root / "assets" / "proposals")
    else:
        write_assets(root)


if __name__ == "__main__":
    main()
