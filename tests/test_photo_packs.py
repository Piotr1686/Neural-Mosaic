"""Choosing photos for the ready-made packs (src/tools/build_photo_packs.py)."""
import json
import zipfile

import numpy as np
import pytest
from PIL import Image

torch = pytest.importorskip("torch")

import src.tools.build_photo_packs as bp
from src.photo_packs import crop_box


def _points(n, seed):
    return torch.from_numpy(np.random.default_rng(seed).random((n, 75), np.float32))


def test_packs_are_nested_full_and_without_repeats():
    X = _points(900, 0)
    chosen = bp.pick([_points(n, n) for n in (50, 200, 600)], X)
    rows = [i for i, _ in chosen]
    assert len(rows) == len(set(rows)) == 600
    assert [size for _, size in chosen] == [50] * 50 + [200] * 150 + [600] * 400


def test_pack_stops_at_the_pool_size():
    chosen = bp.pick([_points(n, n) for n in (50, 200)], _points(120, 0))
    assert len({i for i, _ in chosen}) == len(chosen) == 120


def test_near_duplicates_are_dropped_but_lookalikes_stay(tmp_path):
    rng = np.random.default_rng(3)
    a, b = (rng.integers(0, 255, (64, 64, 3), np.uint8) for _ in range(2))
    paths = [tmp_path / f"{i}.png" for i in range(3)]
    for path, rgb in zip(paths, (a, a, b)):
        Image.fromarray(rgb).save(path)
    X = _points(1, 0).repeat(8, 1)[:3]             # same colours, two pictures
    X = torch.cat([X, _points(5, 9) + 5])
    keep = bp.drop_duplicates(paths + [paths[2]] * 5, X)
    assert keep[:3].tolist() == [True, False, True]


@pytest.mark.parametrize("name,key", [
    ("coco_000000000139.jpg", "coco_139"),
    ("coco_train_000000000139.jpg", "coco_train_139"),
    ("food_139.jpg", ""), ("coco_other.jpg", "")])
def test_library_names_map_to_coco_numbers(name, key):
    assert bp.record_key(name) == key


def test_records_keep_the_two_splits_apart(tmp_path):
    for archive, member, _, _ in bp.ARCHIVES:
        image = {"id": 7, "license": 4,
                 "flickr_url": "http://farm1.staticflickr.com/2/12345_ab9c_z.jpg"}
        with zipfile.ZipFile(tmp_path / archive, "w") as zf:
            zf.writestr(member, json.dumps({"images": [image]}))
    records = bp.coco_records(tmp_path)
    assert set(records) == {"coco_7", "coco_train_7"}
    assert records["coco_7"]["page"] == "https://www.flickr.com/photo.gne?id=12345"


def test_no_derivatives_licences_are_never_offered():
    assert not {3, 6} & set(bp.LICENCES)
    assert set(bp.FREE) <= set(bp.LICENCES)


def test_crops_are_nested_limited_per_photo_and_from_photos_of_the_pack():
    sizes = [100] * 100 + [300] * 200
    owner = np.repeat(np.arange(300), 4)
    D = _points(3000, 5)
    chosen = bp.pick_crops(D, _points(300, 6), sizes, _points(1200, 7), owner)
    rows = [i for i, _ in chosen]
    assert len(rows) == len(set(rows)) == 30
    assert [size for _, size in chosen] == [100] * 10 + [300] * 20
    assert all(sizes[owner[i]] <= size for i, size in chosen)
    assert np.bincount(owner[rows]).max() <= bp.CROPS_PER_PHOTO


def test_crop_cell_marks_the_same_place_at_every_photo_size(tmp_path):
    img = Image.new("RGB", (320, 240), (128, 128, 128))
    img.paste((220, 20, 20), (160, 120, 320, 240))
    path = tmp_path / "a.png"
    img.save(path)
    cells, features = bp.crop_candidates(path)
    red = [c for c, f in zip(cells, features) if np.ptp(f.reshape(25, 3), axis=0).max() < 1e-3]
    assert red and len(cells) == len(features)
    for size in ((320, 240), (640, 480)):
        for cell in red:
            left, top, right, bottom = crop_box(cell, *size)
            assert right - left == bottom - top == size[1] // 2
            part = np.asarray(img.resize(size, Image.NEAREST).crop((left, top, right, bottom)))
            assert (part == (220, 20, 20)).all()


def test_grey_photo_offers_no_crops(tmp_path):
    Image.new("RGB", (100, 80), (90, 90, 90)).save(tmp_path / "g.png")
    cells, features = bp.crop_candidates(tmp_path / "g.png")
    assert cells == [] and features.shape == (0, 75)
