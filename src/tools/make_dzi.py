"""
src/tools/make_dzi.py
---------------------
Generates a Deep Zoom Image (DZI) pyramid from a mosaic (JPG or PNG).

Output layout:
    <out_dir>/<stem>.dzi          -- XML descriptor
    <out_dir>/<stem>_files/<N>/   -- tile directories per level
    <out_dir>/<stem>.html         -- page that shows the mosaic, also offline

Tile size: 256 px, overlap: 1 px, JPEG quality: 70.
Optimised for GitHub Pages hosting (small tile count, low quality).

Usage:
    python -m src.tools.make_dzi <input> <out_dir>
    python -m src.tools.make_dzi <input> <out_dir> --max-level 13
"""
import argparse
import html
import json
import math
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image

from ..app_paths import RESOURCES

Image.MAX_IMAGE_PIXELS = None  # allow 16K mosaics and 4:1 panoramas (324 Mpx)

TILE_SIZE = 256
OVERLAP = 1
JPEG_QUALITY = 70
WEB_DIR = RESOURCES / "assets" / "web"

DZI_TEMPLATE = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Image TileSize="{tile_size}" Overlap="{overlap}" Format="jpg"'
    ' xmlns="http://schemas.microsoft.com/deepzoom/2008">\n'
    '  <Size Width="{width}" Height="{height}"/>\n'
    '</Image>\n'
)


def _level_size(orig_w: int, orig_h: int, max_level: int, level: int) -> tuple[int, int]:
    scale = 2 ** (level - max_level)
    w = max(1, math.ceil(orig_w * scale))
    h = max(1, math.ceil(orig_h * scale))
    return w, h


def write_page(out_dir: Path, stem: str, width: int, height: int) -> Path:
    """Write <stem>.html, which shows the pyramid without any other program.

    The viewer library is inside the page, so it opens with a double click, has
    no need of the internet and can be put on a web server as it is.
    """
    source = {"Image": {
        "xmlns": "http://schemas.microsoft.com/deepzoom/2008",
        "Url": quote(f"{stem}_files") + "/",
        "Format": "jpg",
        "Overlap": OVERLAP,
        "TileSize": TILE_SIZE,
        "Size": {"Width": width, "Height": height},
    }}
    page = (WEB_DIR / "viewer.html").read_text(encoding="utf-8")
    for mark, text in (
        ("__SOURCE__", json.dumps(source)),
        ("__LICENSE__", (WEB_DIR / "openseadragon-LICENSE.txt").read_text(encoding="utf-8").strip()),
        ("__VIEWER__", (WEB_DIR / "openseadragon.min.js").read_text(encoding="utf-8")),
        ("__TITLE__", html.escape(stem)),
    ):
        page = page.replace(mark, text)
    path = out_dir / f"{stem}.html"
    path.write_text(page, encoding="utf-8")
    return path


def make_dzi(
    input_path: Path,
    out_dir: Path,
    max_level_cap: int | None = None,
    skip_existing: bool = True,
    progress_cb=None,
    web_page: bool = True,
) -> Path:
    """Build a DZI pyramid. With ``skip_existing`` (default) any tile already on
    disk with non-zero size is left untouched — re-running on an interrupted or
    partial export only fills the gaps (same idempotency philosophy as the batch
    CLI). Pass ``skip_existing=False`` to force a full regeneration.

    ``progress_cb``, if given, is called ``progress_cb(done, total)`` as tiles
    are processed (``done`` counts both written and skipped tiles, ``total`` is
    the full tile count across every pyramid level), throttled to ~100 calls.
    Mirrors the render progress_cb contract so the GUI can drive a progress bar.

    Returns the file to open: the page, or the descriptor without ``web_page``.
    """
    print(f"Loading {input_path.name} ...")
    img = Image.open(input_path).convert("RGB")
    orig_w, orig_h = img.size
    print(f"  Source: {orig_w}x{orig_h} px")

    max_level = math.ceil(math.log2(max(orig_w, orig_h)))

    if max_level_cap is not None and max_level_cap < max_level:
        cap_size = 2 ** max_level_cap
        # Downscale so longest side == cap_size
        ratio = cap_size / max(orig_w, orig_h)
        new_w = max(1, round(orig_w * ratio))
        new_h = max(1, round(orig_h * ratio))
        print(f"  Capping at level {max_level_cap} -> resizing to {new_w}x{new_h}")
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        orig_w, orig_h = new_w, new_h
        max_level = max_level_cap

    stem = input_path.stem
    dzi_path = out_dir / f"{stem}.dzi"
    files_dir = out_dir / f"{stem}_files"
    files_dir.mkdir(parents=True, exist_ok=True)

    # Total tile count across every level, so progress_cb can report a fraction
    # up front (a pre-pass over sizes only — no image work).
    total_tiles = sum(
        math.ceil(_level_size(orig_w, orig_h, max_level, lv)[0] / TILE_SIZE)
        * math.ceil(_level_size(orig_w, orig_h, max_level, lv)[1] / TILE_SIZE)
        for lv in range(max_level, -1, -1)
    )
    step = max(1, total_tiles // 100)

    # Build pyramid level by level (top-down: level 0 = 1x1)
    # We iterate from max_level down to 0
    level_img = img
    written = skipped = processed = 0
    for level in range(max_level, -1, -1):
        lw, lh = _level_size(orig_w, orig_h, max_level, level)

        if level < max_level:
            level_img = img.resize((lw, lh), Image.Resampling.LANCZOS)

        level_dir = files_dir / str(level)
        level_dir.mkdir(exist_ok=True)

        cols = math.ceil(lw / TILE_SIZE)
        rows = math.ceil(lh / TILE_SIZE)

        for row in range(rows):
            for col in range(cols):
                tile_path = level_dir / f"{col}_{row}.jpg"
                if skip_existing and tile_path.exists() and tile_path.stat().st_size > 0:
                    skipped += 1
                else:
                    x0 = max(0, col * TILE_SIZE - OVERLAP)
                    y0 = max(0, row * TILE_SIZE - OVERLAP)
                    x1 = min(lw, (col + 1) * TILE_SIZE + OVERLAP)
                    y1 = min(lh, (row + 1) * TILE_SIZE + OVERLAP)
                    tile = level_img.crop((x0, y0, x1, y1))
                    tile.save(tile_path, "JPEG", quality=JPEG_QUALITY)
                    written += 1
                processed += 1
                if progress_cb is not None and (
                    processed % step == 0 or processed == total_tiles
                ):
                    progress_cb(processed, total_tiles)

        if level % 3 == 0 or level == max_level:
            print(f"  Level {level:2d}  {lw}x{lh}  ({cols}x{rows} tiles)")

    if skipped:
        print(f"  Tiles written: {written}  (skipped {skipped} already on disk)")

    dzi_path.write_text(
        DZI_TEMPLATE.format(
            tile_size=TILE_SIZE,
            overlap=OVERLAP,
            width=orig_w,
            height=orig_h,
        ),
        encoding="utf-8",
    )
    print(f"  Saved: {dzi_path}")

    # Report disk usage
    total = sum(f.stat().st_size for f in files_dir.rglob("*") if f.is_file())
    print(f"  Tiles: {total / 1_048_576:.1f} MB in {files_dir}")

    if not web_page:
        return dzi_path
    page = write_page(out_dir, stem, orig_w, orig_h)
    print(f"  Open in a browser: {page}")
    return page


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate DZI pyramid from mosaic image")
    parser.add_argument("input", help="Input image (JPG or PNG)")
    parser.add_argument("out_dir", help="Output directory (will be created if missing)")
    parser.add_argument(
        "--max-level",
        type=int,
        default=None,
        metavar="N",
        help="Cap pyramid at level N (2^N px on longest side). Use 13 for ~8K.",
    )
    parser.add_argument(
        "--no-skip",
        action="store_true",
        help="Regenerate every tile even if it already exists (default: skip existing).",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: input not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    make_dzi(input_path, out_dir, max_level_cap=args.max_level, skip_existing=not args.no_skip)


if __name__ == "__main__":
    main()
