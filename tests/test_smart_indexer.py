"""Tests for src/indexer_smart.py — LAB feature extraction and index creation."""
import pickle
import tempfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

skimage = pytest.importorskip("skimage.color", reason="scikit-image not installed")


# ---------------------------------------------------------------------------
# Unit tests — the grid comes from the part of the photo that gets pasted
# ---------------------------------------------------------------------------

def _features(img: Image.Image, tmp_path: Path) -> np.ndarray:
    from src.indexer_smart import colour_grid, grid_features

    path = tmp_path / "tile.png"
    img.save(path)
    return grid_features(colour_grid(path)[None])[0]


def _photo(width, height, seed=0):
    rng = np.random.default_rng(seed)
    small = rng.integers(0, 255, (6, 9, 3), np.uint8)
    return Image.fromarray(small).resize((width, height), Image.Resampling.BICUBIC)


@pytest.fixture
def engine():
    from src.engine_smart import SmartEngine

    return SmartEngine.__new__(SmartEngine)


@pytest.mark.parametrize("size", [(60, 60), (90, 60), (61, 100), (250, 187)])
def test_features_equal_the_engine_features_of_the_centre_square(size, tmp_path, engine):
    from src.indexer_smart import centre_box

    img = _photo(*size)
    expected = engine._compute_sector_feature(img.crop(centre_box(*size)), edge_aware=True)
    assert np.array_equal(_features(img, tmp_path), expected)


@pytest.mark.parametrize("size", [(60, 60), (90, 60), (61, 100), (250, 187)])
def test_centre_square_is_what_the_engine_pastes(size, engine):
    from src.indexer_smart import centre_box

    img, side = _photo(*size), min(size)
    pasted = engine._smart_crop(img, side, side)
    assert np.array_equal(np.asarray(pasted), np.asarray(img.crop(centre_box(*size))))


@pytest.mark.parametrize("size", [(240, 180), (180, 240), (240, 240)])
def test_every_aspect_uses_the_part_the_engine_pastes(size, tmp_path, engine):
    from src.indexer_smart import ASPECTS, centre_box, colour_grids

    img = _photo(*size)
    img.save(tmp_path / "t.png")
    grids = colour_grids(tmp_path / "t.png")
    assert grids.shape == (len(ASPECTS), 5, 5, 3) and grids.dtype == np.uint8
    for grid, aspect in zip(grids, ASPECTS):
        box = centre_box(*size, aspect)
        w, h = box[2] - box[0], box[3] - box[1]
        part = img.crop(box)
        assert np.array_equal(np.asarray(engine._smart_crop(img, w, h)), np.asarray(part))
        assert np.array_equal(grid, np.asarray(part.resize((5, 5), Image.Resampling.BOX)))


def test_parts_that_never_reach_the_tile_do_not_count(tmp_path):
    plain = Image.new("RGB", (100, 100), (200, 30, 30))
    framed = Image.new("RGB", (180, 100), (20, 200, 60))
    framed.paste(plain, (40, 0))
    assert np.array_equal(_features(framed, tmp_path), _features(plain, tmp_path))


def test_feature_layout_and_range(tmp_path):
    white = _features(Image.new("RGB", (50, 50), (255, 255, 255)), tmp_path)
    black = _features(Image.new("RGB", (50, 50), (0, 0, 0)), tmp_path)
    assert white.shape == (79,) and white.dtype == np.float32
    assert np.allclose(white[0:75:3], 1, atol=.01) and np.allclose(white[75:], 2, atol=.02)
    assert np.allclose(black[0:75:3], 0, atol=.01) and np.allclose(black[75:], 0, atol=.02)


# ---------------------------------------------------------------------------
# Integration test — SmartIndexer.run()
# ---------------------------------------------------------------------------

class TestSmartIndexerRun:
    def test_creates_index_file(self):
        from src.indexer_smart import SmartIndexer

        with tempfile.TemporaryDirectory() as tmp:
            lib_dir = Path(tmp) / "tiles"
            lib_dir.mkdir()
            index_path = Path(tmp) / "test_index.pkl"

            Image.new("RGB", (60, 60), (200, 100, 50)).save(lib_dir / "a.jpg")
            Image.new("RGB", (60, 60), (50, 200, 100)).save(lib_dir / "b.jpg")

            SmartIndexer(library_path=str(lib_dir), index_path=str(index_path)).run()

            assert index_path.exists()

    def test_index_has_required_keys(self):
        from src.indexer_smart import SmartIndexer

        with tempfile.TemporaryDirectory() as tmp:
            lib_dir = Path(tmp) / "tiles"
            lib_dir.mkdir()
            index_path = Path(tmp) / "test_index.pkl"

            Image.new("RGB", (60, 60), (128, 128, 128)).save(lib_dir / "c.jpg")

            SmartIndexer(library_path=str(lib_dir), index_path=str(index_path)).run()

            with open(index_path, "rb") as f:
                data = pickle.load(f)

            assert "paths" in data
            assert "features" in data
            assert data["schema_version"] == "5x5_edge_aspects"

    def test_index_shape_matches_image_count(self):
        from src.indexer_smart import SmartIndexer

        n = 5
        with tempfile.TemporaryDirectory() as tmp:
            lib_dir = Path(tmp) / "tiles"
            lib_dir.mkdir()
            index_path = Path(tmp) / "test_index.pkl"

            for i in range(n):
                Image.new("RGB", (60, 60), (i * 40, 100, 200)).save(lib_dir / f"img_{i}.jpg")

            SmartIndexer(library_path=str(lib_dir), index_path=str(index_path)).run()

            with open(index_path, "rb") as f:
                data = pickle.load(f)

            assert len(data["paths"]) == n
            assert data["features"].shape[0] == n
            assert data["features"].shape[1] in (75, 79)
            assert data["features"].dtype == np.float32
            assert data["grids"].shape == (n, len(data["aspects"]), 5, 5, 3)

    def test_empty_library_does_not_create_index(self):
        from src.indexer_smart import SmartIndexer

        with tempfile.TemporaryDirectory() as tmp:
            lib_dir = Path(tmp) / "tiles"
            lib_dir.mkdir()
            index_path = Path(tmp) / "test_index.pkl"

            SmartIndexer(library_path=str(lib_dir), index_path=str(index_path)).run()

            assert not index_path.exists()

    def test_unreadable_file_is_skipped_and_order_kept(self, tmp_path):
        from src.indexer_smart import SmartIndexer

        lib_dir = tmp_path / "tiles"
        lib_dir.mkdir()
        for i, level in enumerate((0, 120, 255)):
            Image.new("RGB", (40, 30), (level,) * 3).save(lib_dir / f"{i}.png")
        (lib_dir / "1b.png").write_bytes(b"not a picture")
        index_path = tmp_path / "index.pkl"
        SmartIndexer(library_path=str(lib_dir), index_path=str(index_path)).run()
        with open(index_path, "rb") as f:
            data = pickle.load(f)
        light = {Path(p).stem: float(v[0]) for p, v in zip(data["paths"], data["features"])}
        assert sorted(light) == ["0", "1", "2"]
        assert light["0"] < light["1"] < light["2"]
        assert not list(tmp_path.glob("*.part"))
