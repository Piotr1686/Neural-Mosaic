"""Choosing photos for the ready-made packs (src/tools/build_photo_packs.py)."""
import csv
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


def _spots(owner, seed=8):
    """Four crops per photo: corners of a square photo, so none overlap."""
    corner = np.arange(len(owner)) % 4
    detail = np.random.default_rng(seed).random(len(owner)) * 12
    return np.stack([corner % 2 * .5, corner // 2 * .5, detail], 1)


def test_crops_are_nested_limited_per_photo_and_from_photos_of_the_pack():
    sizes = [100] * 100 + [300] * 200
    owner = np.repeat(np.arange(300), 4)
    chosen = bp.pick_crops(_points(3000, 5), _points(300, 6), sizes, _points(1200, 7),
                           owner, _spots(owner))
    rows = [i for i, _ in chosen]
    assert len(rows) == len(set(rows)) == 60
    assert [size for _, size in chosen] == [100] * 20 + [300] * 40
    assert all(sizes[owner[i]] <= size for i, size in chosen)
    assert np.bincount(owner[rows]).max() <= bp.CROPS_PER_PHOTO


def test_overlapping_crops_of_one_photo_are_never_both_taken():
    owner = np.repeat(np.arange(100), 4)
    spots = _spots(owner)
    spots[:, :2] *= .5                              # now all four overlap
    chosen = bp.pick_crops(_points(3000, 5), _points(100, 6), [100] * 100,
                           _points(400, 7), owner, spots)
    assert len(chosen) == 20
    assert np.bincount(owner[[i for i, _ in chosen]]).max() == 1


def test_crop_with_a_motif_wins_over_an_equally_coloured_flat_one():
    C = _points(100, 7).repeat_interleave(2, 0)     # pairs of the same colours
    owner = np.arange(200)
    spots = np.zeros((200, 3))
    spots[1::2, 2] = 9
    chosen = bp.pick_crops(_points(3000, 5), _points(200, 6), [200] * 200, C, owner, spots)
    assert len(chosen) == 40
    order = [i for i, _ in chosen]
    # A flat crop only gets its turn once its twin with a motif is taken.
    assert all(i % 2 or i + 1 in order[:n] for n, i in enumerate(order))


def test_detail_tells_a_wall_from_a_pattern(tmp_path):
    img = Image.new("RGB", (160, 80), (200, 40, 40))
    img.paste(Image.fromarray(np.random.default_rng(0).integers(0, 255, (80, 80, 3), np.uint8)),
              (80, 0))
    img.save(tmp_path / "a.png")
    spots = bp.crop_spots(tmp_path / "a.png", ["0.0000 0.0000 0.5", "0.7500 0.5000 0.5"])
    assert spots[0].tolist() == [0, 0, 0]
    assert spots[1, :2].tolist() == [1.5, .5] and spots[1, 2] > bp.CROP_DETAIL
    assert bp.crop_spots(tmp_path / "a.png", []).shape == (0, 3)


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


def test_spares_are_nearest_and_never_share_a_photo():
    A, B = _points(40, 1), _points(300, 2)
    source = np.repeat(np.arange(150), 2)
    found = bp.pick_spares(A, B, source)
    assert (found >= 0).all()
    assert len(set(source[found].ravel().tolist())) == found.size
    assert found[0, 0] == int((B - A[0]).norm(dim=1).argmin())    # first in line


def test_spares_end_with_the_pool():
    found = bp.pick_spares(_points(40, 1), _points(50, 2), np.arange(50))
    assert (found[:, 0] >= 0).all() and (found[:, 1] >= 0).sum() == 10
    assert len(set(found[found >= 0].tolist())) == 50


def test_list_gets_spares_only_for_offered_rows_and_can_be_redone(tmp_path):
    rng = np.random.default_rng(4)
    photos, records = [], []
    for i in range(12):
        colour = rng.integers(0, 255, 3)
        colour[i % 3] = 255
        colour[(i + 1) % 3] = 0
        photos.append(tmp_path / f"{i}.png")
        Image.new("RGB", (80, 60), tuple(int(c) for c in colour)).save(photos[-1])
        records.append({"id": i, "split": "train2017", "licence": 4, "page": f"p{i}"})
    path = tmp_path / "pack.csv"
    crop = bp.crop_candidates(photos[0])[0][0]
    listed = [[5, "train2017", 0, "CC BY 2.0", "p0", ""], [5, "train2017", 1, "CC BY 2.0", "p1", ""],
              [9, "train2017", 2, "CC BY 2.0", "p2", ""], [5, "train2017", 0, "CC BY 2.0", "p0", crop]]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([bp.COLUMNS[:-1], *listed])
    X = _points(12, 8)
    bp.add_spares(path, photos, records, X, largest=5)
    first = path.read_bytes()
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["spare"] for r in rows] == ["", "1", "2"] * 2 + ["", "", "1", "2"]
    spares = [r for r in rows if r["spare"]]
    assert not {r["id"] for r in spares} & {"0", "1"}
    assert [bool(r["crop"]) for r in spares] == [False] * 4 + [True] * 2
    bp.add_spares(path, photos, records, X, largest=5)
    assert path.read_bytes() == first
