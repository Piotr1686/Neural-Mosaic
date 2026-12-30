"""Tiles are matched against the part of a photo that their proportions show."""
import threading

import numpy as np
import pytest
from PIL import Image

from src.engine_smart import SmartEngine
from src.indexer_smart import ASPECTS, SQUARE, colour_grids, grid_features


def _engine(paths, with_grids=True):
    e = SmartEngine.__new__(SmartEngine)
    grids = np.stack([colour_grids(p) for p in paths])
    e.paths = [str(p) for p in paths]
    e.features = grid_features(grids[:, SQUARE])
    if with_grids:
        e.grids, e.aspects = grids, ASPECTS
    e.settings = {"allow_mirror": True, "edge_aware": False,
                  "freq_penalty": 0.0, "freq_tolerance_de": 0.0}
    e._neighbors_cache, e._neighbors_lock = {}, threading.Lock()
    return e


@pytest.fixture
def library(tmp_path):
    """Two photos: each is right for a 3:1 tile or a square one, never both."""
    strip = Image.new("RGB", (300, 300), (20, 60, 200))      # red only in the middle strip
    strip.paste((220, 20, 20), (0, 100, 300, 200))
    square = Image.new("RGB", (300, 300), (200, 40, 40))     # nearly the red, all over
    paths = [tmp_path / "strip.png", tmp_path / "square.png"]
    strip.save(paths[0])
    square.save(paths[1])
    return paths


def test_each_tile_takes_the_nearest_proportions(library):
    e = _engine(library)
    sizes = [(90, 30), (30, 90), (50, 50), (52, 50), (70, 50), (100, 50), (2000, 10)]
    bank, features = e._feature_banks(sizes, edge_aware=False)
    assert [round(ASPECTS[k], 2) for k in bank] == [3.0, .33, 1.0, 1.0, 1.41, 2.0, 3.0]
    assert set(features) == set(bank.tolist())
    for k, f in features.items():
        assert np.array_equal(f, grid_features(e.grids[:, k])[:, :75])


@pytest.mark.parametrize("with_grids,winner", [(True, "strip"), (False, "square")])
def test_elongated_tiles_get_the_photos_whose_strip_matches(library, with_grids, winner):
    # Many copies of both, so the no-repeat rule never forces the wrong one.
    e = _engine([p for p in library for _ in range(40)], with_grids)
    e._do_render(Image.new("RGB", (600, 400), (220, 20, 20)), "rectangle_3x1", 1.0)
    placed = {name: sum(int(c) for p, c in zip(e.paths, e.last_used_counts) if name in p)
              for name in ("strip.png", "square.png")}
    # The grid also makes one row of 6 tiles wholly above the frame. They sample
    # black, paint nothing and may take either photo.
    assert placed.pop(f"{winner}.png") >= 78 and sum(placed.values()) <= 6


@pytest.mark.parametrize("edge_aware,dims", [(False, 75), (True, 79)])
def test_index_without_grids_uses_the_ready_features(library, edge_aware, dims):
    e = _engine(library, with_grids=False)
    bank, features = e._feature_banks([(90, 30), (50, 50)], edge_aware)
    assert bank.tolist() == [0, 0] and list(features) == [0]
    assert np.array_equal(features[0], e.features[:, :dims])


def test_banks_are_reused_and_only_the_last_shape_is_kept(library):
    e = _engine(library)
    first = e._feature_banks([(90, 30)], False)[1]
    again = e._feature_banks([(90, 30)], False)[1]
    k = ASPECTS.index(3.0)
    assert np.shares_memory(first[k], again[k])
    e._feature_banks([(50, 50)], False)
    assert e._bank_cache[1] == {}
