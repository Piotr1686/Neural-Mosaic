"""
src/tools/gen_group_proposals.py
--------------------------------
Contact sheet of the group layouts: one picture per shape and layout.

The layouts themselves live in ``src/shape_groups.py``. The number in a file
name is the layout number used by the GUI, the CLI and ``DEFAULT_LAYOUT``.

Usage:  python -m src.tools.gen_group_proposals OUT_DIR [shape ...]
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from src.engine_smart import SmartEngine, shape_names
from src.shape_groups import DEFAULT_LAYOUT, layout_titles, measure

S = 40                       # tile edge the geometry is built at
OUT = (600, 480)             # size of one proposal picture
ASPECT = OUT[0] / OUT[1]
HUES = [(232, 170, 72), (72, 128, 190), (206, 92, 84), (88, 160, 120),
        (150, 112, 184), (222, 206, 160), (70, 150, 164), (200, 130, 160)]


def _engine():
    return SmartEngine.__new__(SmartEngine)       # geometry only, no tile index


def draw(polys, g2, g3, w, h):
    """Label maps instead of shared edges, so T-junctions need no special care."""
    k = 1.5 * OUT[0] / w
    size = (round(w * k), round(h * k))
    # cv2, not Pillow: Pillow drops whole scanlines of curved outlines.
    lab = np.full(size[::-1], -1, np.int32)
    for i, p in enumerate(polys):
        cv2.fillPoly(lab, [np.rint(np.asarray(p) * k * 16).astype(np.int32)], i, shift=4)
    if (lab < 0).any():
        near = distance_transform_edt(lab < 0, return_distances=False, return_indices=True)
        lab = lab[tuple(near)]
    g2 = np.unique(g2, return_inverse=True)[1].ravel()
    g3 = np.unique(g3, return_inverse=True)[1].ravel()
    hue = colour(g3[lab], g3.max() + 1, len(HUES))
    tone = colour(g2[lab], g2.max() + 1, 5)
    base = np.array(HUES, float)[hue[g3]]
    shade = np.array([.70, .84, .97, 1.10, 1.22])[tone[g2]]
    rgb = np.clip(base * shade[:, None], 0, 255).astype(np.uint8)[lab]
    for g, width, col in ((np.arange(len(polys)), 1, None), (g2, 3, (24, 24, 28)),
                          (g3, 7, (8, 8, 10))):
        m = g[lab]
        e = np.zeros(m.shape, np.uint8)
        e[:, 1:] |= m[:, 1:] != m[:, :-1]
        e[1:] |= m[1:] != m[:-1]
        if width > 1:
            e = cv2.dilate(e, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width)))
        on = e > 0
        rgb[on] = (rgb[on] * .72).astype(np.uint8) if col is None else col
    return Image.fromarray(rgb).resize(OUT, Image.Resampling.LANCZOS)


def colour(lab, n, k):
    """Greedy colouring of a label map so touching regions differ."""
    pairs = set()
    for a, b in ((lab[:, 1:], lab[:, :-1]), (lab[1:], lab[:-1])):
        m = a != b
        pairs |= set(map(tuple, np.unique(np.c_[a[m], b[m]], axis=0)))
    near = [set() for _ in range(n)]
    for a, b in pairs:
        near[a].add(b)
        near[b].add(a)
    out = np.full(n, -1)
    for i in range(n):
        used = [sum(out[j] == c for j in near[i]) for c in range(k)]
        out[i] = min(range(k), key=lambda c: (used[c], (c - i * 3) % k))
    return out


def typical(polys, g, w, h):
    """Median tile count of the groups the frame does not cut."""
    C, _ = measure(polys)
    g = np.unique(g, return_inverse=True)[1].ravel()
    cut = np.unique(g[((C < S) | (C > [w - S, h - S])).any(1)])
    size = np.delete(np.bincount(g), cut)
    return int(np.median(size)) if len(size) else None


def frame(shape, layout):
    """Frame that shows about nine super-groups, within sane limits."""
    w, h = 1200, 1000
    polys, _, g3 = _engine()._group_cells(shape, w, h, S, layout)
    C, _ = measure(polys)
    per_tile = w * h / ((C > 0) & (C < [w, h])).all(1).sum()
    tiles = typical(polys, g3, w, h) or len(polys) / 4
    h = int(math.sqrt(min(4200, max(260, 9 * tiles)) * per_tile / ASPECT))
    return int(h * ASPECT), h


def run(job):
    shape, out = job
    res = []
    for layout, title in layout_titles(shape).items():
        w, h = frame(shape, layout)
        polys, g2, g3 = _engine()._group_cells(shape, w, h, S, layout)
        name = f"{shape}_{layout}.jpg"
        draw(polys, g2, g3, w, h).save(Path(out) / name, quality=88)
        res.append({"file": name, "layout": layout, "title": title,
                    "default": layout == DEFAULT_LAYOUT[shape],
                    "per_group": typical(polys, g2, w, h),
                    "per_super": typical(polys, g3, w, h)})
    return shape, res


if __name__ == "__main__":
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    names = sys.argv[2:] or shape_names()
    index = out_dir / "index.json"
    data = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    with ProcessPoolExecutor(6) as pool:
        for shape, res in pool.map(run, [(n, str(out_dir)) for n in names]):
            data[shape] = res
            print(shape, [(r["per_group"], r["per_super"]) for r in res])
    index.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
