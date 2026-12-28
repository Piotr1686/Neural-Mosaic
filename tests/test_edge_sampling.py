"""Frame-crossing tiles must be matched on what they actually show.

Kites, spectre and the generic polygon path used to pad the off-canvas part of
an edge tile with black and average it into the tile's colour, so the frame
grew a dark rim (measured at 8K on a real sky: 16.4% dark pixels in the top
40 px of `koch_snowflake`, against 7.1% inside).

On a flat target the right answer is known exactly: every sector, wherever it
sits, has the feature of that one colour.
"""
import threading

import numpy as np
import pytest
from PIL import Image

from src.engine_smart import SmartEngine, _LazyMask, shape_names

SKY = (126, 156, 206)

# These grids also emit rows lying entirely above or below the frame. Their
# crop is empty, so their feature is black, but they never paint a pixel.
# Dropping them would shift tile usage and break the byte-exact `square` golden.
OFF_CANVAS_ROWS = {"square", "brick_wall", "rectangle_3x1", "triangle"}


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    e = SmartEngine(index_path="__none__.pkl")
    tmp = tmp_path_factory.mktemp("edge_lib")
    paths, feats = [], []
    for i in range(8):
        img = Image.new("RGB", (60, 60), (100 + i, 150, 200))
        p = tmp / f"tile_{i}.png"
        img.save(p)
        paths.append(str(p))
        feats.append(e._compute_sector_feature(img, edge_aware=True))
    e.paths = paths
    e.features = np.array(feats, dtype=np.float32)
    return e


def _sampled_features(engine, monkeypatch, shape, edge_aware):
    seen = []
    original = SmartEngine._compute_sector_feature

    def spy(self, img, ea):
        vec = original(self, img, ea)
        seen.append(vec)
        return vec

    monkeypatch.setattr(SmartEngine, "_compute_sector_feature", spy)
    engine.settings = {"allow_mirror": False, "edge_aware": edge_aware,
                       "freq_penalty": 30.0, "freq_tolerance_de": 2.0}
    engine._neighbors_cache = {}
    engine._neighbors_lock = threading.Lock()
    engine._do_render(Image.new("RGB", (300, 220), SKY), shape, tile_scale=0.5)
    return np.array(seen), original(
        engine, Image.new("RGB", (50, 50), SKY), edge_aware)


@pytest.mark.parametrize(
    "shape", [s for s in shape_names() if s not in OFF_CANVAS_ROWS])
def test_flat_target_gives_flat_features_up_to_the_frame(engine, monkeypatch, shape):
    feats, expected = _sampled_features(engine, monkeypatch, shape, False)
    # One 8-bit step of the mean colour is ~0.004 in feature units.
    assert np.abs(feats - expected).max() < 0.01


@pytest.mark.parametrize("shape", ["kites", "spectre", "penrose"])
def test_edge_aware_features_are_clean_at_the_frame_too(engine, monkeypatch, shape):
    feats, expected = _sampled_features(engine, monkeypatch, shape, True)
    assert feats.shape[1] == 79
    assert np.abs(feats - expected).max() < 0.02


def _square_mask(size):
    return _LazyMask([(0, 0), (size, 0), (size, size), (0, size)], size, size, aa=1)


def test_hidden_cells_carry_no_weight(engine):
    """Left 2/5 of the tile hangs off the frame: those columns weigh nothing."""
    target = Image.new("RGB", (200, 200), SKY)
    sector = engine._sample_masked_sector(
        target, -20, 50, _square_mask(50), 50, 50, False)
    cells = sector["wmask"].reshape(5, 5, 3)
    assert np.all(cells[:, :2] == 0)
    assert np.all(cells[:, 2:] > 0)


def test_tile_with_no_visible_pixels_is_dropped(engine):
    """The bbox reaches the frame but the polygon itself does not."""
    target = Image.new("RGB", (200, 200), SKY)
    corner = _LazyMask([(0, 0), (20, 0), (0, 20)], 50, 50, aa=1)
    assert engine._sample_masked_sector(
        target, -40, -40, corner, 50, 50, False) is None
