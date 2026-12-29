"""Guards for the three fixes from the 49-shape audit (S6b).

P1: without borders, seams must not let a black canvas through.
P2: hexagon_romb must sample each romb where it is painted.
P3: a photo must not come back within the no-repeat radius.
"""
import threading

import numpy as np
import pytest
from PIL import Image
from scipy.spatial import cKDTree

import src.engine_smart as engine_smart
from src.engine_smart import SmartEngine, no_repeat_radius


def _engine(tmp_path, colours):
    e = SmartEngine(index_path="__none__.pkl")
    paths, feats = [], []
    for i, colour in enumerate(colours):
        img = Image.new("RGB", (60, 60), colour)
        path = tmp_path / f"tile_{i}.png"
        img.save(path)
        paths.append(str(path))
        feats.append(e._compute_sector_feature(img, edge_aware=True))
    e.paths = paths
    e.features = np.array(feats, dtype=np.float32)
    e.settings = {"allow_mirror": False, "edge_aware": False,
                  "freq_penalty": 30.0, "freq_tolerance_de": 2.0}
    e._neighbors_cache = {}
    e._neighbors_lock = threading.Lock()
    return e


# --- P1 ---------------------------------------------------------------------

@pytest.mark.parametrize("shape", ["dragon", "koch_island", "koch_snowflake", "hexagon"])
def test_white_photo_and_white_tiles_leave_no_dark_seam(tmp_path, shape):
    e = _engine(tmp_path, [(255, 255, 255)])
    out = np.asarray(e._do_render(Image.new("RGB", (400, 300), "white"), shape, 0.5))
    assert out.min() >= 254


def test_gap_mode_keeps_its_black_borders(tmp_path):
    e = _engine(tmp_path, [(255, 255, 255)])
    out = np.asarray(e._do_render(Image.new("RGB", (400, 300), "white"), "hexagon",
                                  0.5, border_mode=True))
    assert (out < 8).all(axis=2).mean() > 0.02


# --- P2 ---------------------------------------------------------------------

def test_hexagon_romb_samples_under_its_own_mask(tmp_path, monkeypatch):
    """On a gradient, each romb's sampled mean equals the photo under its mask."""
    w, h = 400, 300
    xs, ys = np.meshgrid(np.arange(w), np.arange(h))
    photo = np.stack([xs * 255 // w, ys * 255 // h, np.full_like(xs, 90)], axis=2)
    photo = photo.astype(np.uint8)
    e = _engine(tmp_path, [(120, 120, 90)])

    sampled, painted = [], []
    fill, blend = SmartEngine._mean_fill_outside_mask, Image.Image.alpha_composite

    def spy_fill(img, mask):
        weights = np.asarray(mask, dtype=float)
        sampled.append((np.asarray(img)[..., :3] * weights[..., None]).sum((0, 1))
                       / weights.sum())
        return fill(img, mask)

    def spy_blend(self, img, dest=(0, 0), source=(0, 0)):
        painted.append((dest, np.asarray(img.getchannel("A"), dtype=float)))
        return blend(self, img, dest, source)

    monkeypatch.setattr(SmartEngine, "_mean_fill_outside_mask", staticmethod(spy_fill))
    monkeypatch.setattr(Image.Image, "alpha_composite", spy_blend)
    e._do_render(Image.fromarray(photo), "hexagon_romb", 0.5)

    assert len(sampled) == len(painted)
    checked = 0
    for mean, ((px, py), alpha) in zip(sampled, painted):
        th, tw = alpha.shape
        if px < 0 or py < 0 or px + tw > w or py + th > h:
            continue
        under = photo[py:py + th, px:px + tw]
        expected = (under * alpha[..., None]).sum((0, 1)) / alpha.sum()
        assert np.abs(mean - expected).max() < 1.0
        checked += 1
    assert checked > 50


# --- P3 ---------------------------------------------------------------------

def test_small_libraries_keep_the_short_radius():
    assert no_repeat_radius(500) == 1.5
    assert no_repeat_radius(engine_smart.SMALL_LIBRARY) == 3.5
    assert no_repeat_radius(450_000) == 3.5


def test_no_photo_returns_within_the_radius(tmp_path, monkeypatch):
    # 60 near-identical tiles: plenty for the ~37 neighbours inside 3.5 tiles.
    monkeypatch.setattr(engine_smart, "SMALL_LIBRARY", 10)
    e = _engine(tmp_path, [(100 + i, 120, 140) for i in range(60)])
    placed = []
    opened = []
    resolve = SmartEngine._resolve_tile_path
    blend = Image.Image.alpha_composite

    def spy_resolve(path, names):
        opened.append(path)
        return resolve(path, names)

    def spy_blend(self, img, dest=(0, 0), source=(0, 0)):
        placed.append(dest)
        return blend(self, img, dest, source)

    monkeypatch.setattr(SmartEngine, "_resolve_tile_path", staticmethod(spy_resolve))
    monkeypatch.setattr(Image.Image, "alpha_composite", spy_blend)
    e._do_render(Image.new("RGB", (600, 500), (130, 120, 140)), "square", 0.5)

    assert len(opened) == len(placed) > 100
    pairs = cKDTree(placed).query_pairs(3.5 * e._base_tile_px(0.5))
    assert pairs
    assert not [p for p in pairs if opened[p[0]] == opened[p[1]]]
