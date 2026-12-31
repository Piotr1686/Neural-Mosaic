"""Downloading ready-made photo packs (src/photo_packs.py), without a network."""
import csv
import hashlib
import io
import time
import types
import zipfile

import pytest
import requests
from PIL import Image

from src import photo_packs as pp
from src.indexer_smart import SmartIndexer
from src.library_dirs import LIBRARY_DIRS, PACK_DIR


def _row(number, crop="", split="unlabeled2017", licence="CC BY 2.0", pack=5000,
         spares=()):
    return {"pack": str(pack), "split": split, "id": str(number), "licence": licence,
            "page": f"https://example.org/{number}", "crop": crop, "spares": list(spares)}


def _jpeg(size=(64, 48)):
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 80, 40)).save(buf, "JPEG")
    return buf.getvalue()


@pytest.fixture
def make(tmp_path, monkeypatch):
    """A downloader for the given rows, fed by ``answer(url)``."""
    def build(rows, answer=None, library=()):
        monkeypatch.setattr(pp, "pack_rows", lambda _size, _free=False: rows)
        pack = pp.PackDownloader(5000, dest=tmp_path / "packs" / "tiles",
                                 library=library)
        pack.urls, pack.messages = [], []

        def get(url, **_kwargs):
            if url == pp.BACKUP_URL:            # see the ``backup`` fixture
                raise requests.ConnectionError
            pack.urls.append(url)
            if answer:
                return answer(url)
            return types.SimpleNamespace(ok=True, status_code=200, content=_jpeg())

        pack.session.get = get
        pack._stop.wait = lambda _s: None
        pack.on_message = pack.messages.append
        return pack
    return build


@pytest.mark.parametrize("free", [False, True])
def test_shipped_lists_are_complete(free):
    small, big = (pp.pack_rows(n, free) for n in pp.PACK_SIZES)
    for size, rows in zip(pp.PACK_SIZES, (small, big)):
        names = {pp.photo_name(r) for r in rows}
        assert len(names) == len(rows) == size * 1.2         # one crop per five photos
        assert sum(not r["crop"] for r in rows) == size
        assert all(r["licence"] and r["page"].startswith("https://") for r in rows)
        assert not any("ND" in r["licence"] for r in rows)
    assert {pp.photo_name(r) for r in small} <= {pp.photo_name(r) for r in big}
    if free:
        assert not any(pp.NON_COMMERCIAL in r["licence"] for r in big)


@pytest.mark.parametrize("free", [False, True])
def test_every_shipped_row_has_two_spares_from_outside_the_list(free):
    rows = pp.pack_rows(max(pp.PACK_SIZES), free)
    listed = {(r["split"], r["id"]) for r in rows}
    spares = [s for r in rows for s in r["spares"]]
    assert all(len(r["spares"]) == 2 for r in rows)
    assert len({pp.photo_name(s) for s in spares}) == len(spares)
    assert not listed & {(s["split"], s["id"]) for s in spares}
    assert all(bool(s["crop"]) == bool(r["crop"]) for r in rows for s in r["spares"])
    assert all(s["licence"] and s["page"].startswith("https://") for s in spares)
    assert not any("ND" in s["licence"] for s in spares)
    if free:
        assert not any(pp.NON_COMMERCIAL in s["licence"] for s in spares)


def _gone(*numbers, status=404):
    """An answer without the given photos."""
    def answer(url):
        lost = int(url[-16:-4]) in numbers
        return types.SimpleNamespace(ok=not lost, status_code=status if lost else 200,
                                     content=_jpeg())
    return answer


@pytest.mark.parametrize("status", [403, 404])
def test_missing_photo_and_its_crop_get_their_own_spares(make, status):
    crop = "0.0000 0.0000 0.5"
    rows = [_row(7, spares=[_row(21, licence="CC BY-SA 2.0"), _row(22)]),
            _row(7, crop, spares=[_row(31, crop), _row(32, crop)])]
    pack = make(rows, _gone(7, status=status))
    assert pack.run() == 2
    assert sorted(f.name for f in pack.dest.glob("*")) == [
        "coco_000000000021.jpg", "coco_000000000031_crop_0000_0000.jpg"]
    assert "2 files come from similar photos" in pack.messages[-1]
    with open(pack.dest.parent / pp.LICENCE_FILE, encoding="utf-8", newline="") as fh:
        first = next(csv.DictReader(fh))
    assert first["licence"] == "CC BY-SA 2.0" and first["page"].endswith("/21")


def test_second_spare_is_used_when_the_first_is_gone_too(make):
    pack = make([_row(7, spares=[_row(21), _row(22)])], _gone(7, 21))
    assert pack.run() == 1
    assert [f.name for f in pack.dest.glob("*")] == ["coco_000000000022.jpg"]


def test_photo_without_any_working_spare_is_reported(make):
    pack = make([_row(7, spares=[_row(21), _row(22)])], _gone(7, 21, 22))
    assert pack.run() == 0
    assert "Not downloaded: 1 (HTTP 404)" in pack.messages[-1]


def test_row_without_spares_is_reported_next_to_a_replaced_one(make):
    pack = make([_row(7, spares=[_row(21)]), _row(7, "0.0000 0.0000 0.5")], _gone(7))
    assert pack.run() == 1
    assert "Not downloaded: 1 (HTTP 404)" in pack.messages[-1]


def test_next_run_does_not_fetch_the_spare_again(make):
    rows = [_row(7, spares=[_row(21), _row(22)])]
    make(rows, _gone(7)).run()
    again = make(rows, _gone(7))
    assert again.run() == 0
    assert [u[-6:] for u in again.urls] == ["07.jpg"]        # only the original
    assert not any("Not downloaded" in m for m in again.messages)


def test_connection_trouble_does_not_use_spares(make):
    def fail(_url):
        raise requests.exceptions.ConnectionError("offline")

    pack = make([_row(7, spares=[_row(21), _row(22)])], fail)
    assert pack.run() == 0
    assert {u[-6:] for u in pack.urls} == {"07.jpg"}


def test_gives_up_when_the_whole_server_refuses(make):
    def refuse(_url):
        time.sleep(.002)
        return types.SimpleNamespace(ok=False, status_code=403, content=b"")

    rows = [_row(i, spares=[_row(1000 + i), _row(2000 + i)]) for i in range(500)]
    pack = make(rows, refuse)
    assert pack.run() == 0
    assert pack.stopped and len(pack.urls) < 500


@pytest.mark.parametrize("free", [False, True])
def test_shipped_photo_has_at_most_two_different_crops(free):
    by_photo = {}
    for r in pp.pack_rows(max(pp.PACK_SIZES), free):
        if r["crop"]:
            by_photo.setdefault((r["split"], r["id"]), []).append(r["crop"])
    assert all(len(set(c)) == len(c) <= 2 for c in by_photo.values())


def test_crop_from_an_older_list_keeps_its_licence(make):
    pack = make([_row(1), _row(2)])
    pack.dest.mkdir(parents=True)
    (pack.dest / "coco_000000000001_crop_9999_0000.jpg").write_bytes(_jpeg())
    pack.run()
    with open(pack.dest.parent / pp.LICENCE_FILE, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["page"][-1] for r in rows] == ["1", "1", "2"]


def test_pack_folder_is_part_of_the_library():
    assert PACK_DIR in LIBRARY_DIRS


def test_photo_and_its_crops_need_one_request(make):
    pack = make([_row(7), _row(7, "0.0000 0.0000 0.5"), _row(7, "0.2500 0.5000 0.5")])
    assert pack.run() == 3
    assert pack.urls == [f"{pp.SERVER}/unlabeled2017/000000000007.jpg"]
    files = sorted(pack.dest.glob("*"))
    assert [f.name for f in files] == [
        "coco_000000000007.jpg", "coco_000000000007_crop_0000_0000.jpg",
        "coco_000000000007_crop_2500_5000.jpg"]
    assert Image.open(files[1]).size == (24, 24)


def test_second_run_downloads_nothing(make):
    rows = [_row(1), _row(2)]
    make(rows).run()
    again = make(rows)
    assert again.run() == 0
    assert again.urls == []


def test_photos_already_in_the_library_are_skipped_but_crops_are_not(make, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    (other / "coco_000000000007.jpg").write_bytes(b"x")
    pack = make([_row(7), _row(8), _row(7, "0.0000 0.0000 0.5")], library=[other])
    pack.run()
    assert sorted(f.name for f in pack.dest.glob("*.jpg")) == [
        "coco_000000000007_crop_0000_0000.jpg", "coco_000000000008.jpg"]


def test_damaged_picture_leaves_no_file(make):
    bad = types.SimpleNamespace(ok=True, status_code=200, content=_jpeg()[:200])
    pack = make([_row(1)], lambda _u: bad)
    assert pack.run() == 0
    assert list(pack.dest.glob("*")) == []
    assert len(pack.urls) == pp.ATTEMPTS
    assert "Not downloaded: 1" in pack.messages[-1]


def test_gives_up_when_nothing_works(make):
    def fail(_url):
        time.sleep(.002)            # real failures are never instant
        raise requests.exceptions.ConnectionError("offline")

    pack = make([_row(i) for i in range(500)], fail)
    assert pack.run() == 0
    assert pack.stopped
    assert len(pack.urls) < 500 * pp.ATTEMPTS / 2


def test_stop_keeps_finished_files(make):
    pack = make([_row(i) for i in range(200)])
    pack.on_progress = lambda done, _total: done >= 5 and pack.stop()
    saved = pack.run()
    assert 5 <= saved < 200
    assert len(list(pack.dest.glob("*.jpg"))) == saved


def test_full_disk_is_reported_before_downloading(make, monkeypatch):
    monkeypatch.setattr(pp.shutil, "disk_usage", lambda _p: types.SimpleNamespace(free=10))
    pack = make([_row(1)])
    with pytest.raises(OSError, match="disk space"):
        pack.run()
    assert pack.urls == []


def test_licence_list_and_non_commercial_note(make):
    pack = make([_row(1, licence="CC BY-NC 2.0"), _row(2)])
    pack.free_only = True
    pack.run()
    with open(pack.dest.parent / pp.LICENCE_FILE, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["licence"] for r in rows] == ["CC BY-NC 2.0", "CC BY 2.0"]
    assert rows[0]["page"] == "https://example.org/1"
    assert "1 files" in pack.messages[-1]


def test_indexer_skips_excluded_tiles(tmp_path, capsys):
    import pickle
    for name in ("good.jpg", "bad.jpg"):
        (tmp_path / name).write_bytes(_jpeg())
    (tmp_path / "excluded.txt").write_text("bad.jpg\n", encoding="utf-8")
    index = tmp_path / "index.pkl"
    SmartIndexer(str(tmp_path), str(index)).run()
    with open(index, "rb") as fh:
        assert [p[-8:] for p in pickle.load(fh)["paths"]] == ["good.jpg"]
    assert "(1 excluded)" in capsys.readouterr().out


# --- the copy on GitHub -------------------------------------------------------

@pytest.fixture
def backup(make, monkeypatch):
    """COCO's server is down; ``data`` is what the copy's address returns."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as pack:
        pack.writestr("LICENCES.csv", "file")
        for n in range(3):
            pack.writestr(f"tiles/coco_{n:012d}.jpg", _jpeg())
    data = buf.getvalue()
    monkeypatch.setattr(pp, "BACKUP_SHA256", hashlib.sha256(data).hexdigest())

    def build(data=data, status=200):
        pack = make([_row(n) for n in range(60)])
        pack.ranges = []

        def get(url, headers=None, **_kwargs):
            if url != pp.BACKUP_URL:
                raise requests.ConnectionError
            reply = requests.Response()
            start = int((headers or {}).get("Range", "bytes=0-")[6:-1])
            pack.ranges.append(start)
            reply.status_code = 206 if start and status == 200 else status
            if start >= len(data):
                reply.status_code = 416
            reply.raw = io.BytesIO(data[start:])
            reply.headers["Content-Length"] = str(len(data) - start)
            return reply

        pack.session.get = get
        return pack
    build.data = data
    return build


def _tiles(pack):
    return sorted(p.name for p in pack.dest.iterdir())


def test_copy_is_used_when_the_server_is_down(backup):
    pack = backup()
    pack.dest.mkdir(parents=True)
    mine = pack.dest / "coco_000000000001.jpg"
    mine.write_bytes(b"mine")
    assert pack.run() == 2
    assert _tiles(pack) == [f"coco_{n:012d}.jpg" for n in range(3)]
    assert mine.read_bytes() == b"mine"
    assert not pack.stopped                     # so the window goes on to the index
    assert sorted(p.name for p in pack.dest.parent.iterdir()) == [pp.LICENCE_FILE, "tiles"]


@pytest.mark.parametrize("have", [100, None])
def test_copy_goes_on_from_a_part(backup, have):
    pack = backup()
    pack.dest.mkdir(parents=True)
    part = pack.dest.parent / (pp.BACKUP_NAME + ".part")
    part.write_bytes(backup.data[:have])
    assert pack.run() == 3
    assert pack.ranges == [len(backup.data[:have])]


@pytest.mark.parametrize("answer", [{"status": 404}, {"data": b"something else"}])
def test_unusable_copy_is_reported_and_leaves_nothing(backup, answer):
    pack = backup(**answer)
    assert pack.run() == 0
    assert pack.stopped and _tiles(pack) == []
    assert any("copy cannot be downloaded" in m for m in pack.messages)
    assert not list(pack.dest.parent.glob("*.part"))


def test_copy_is_not_fetched_after_the_user_stops(backup):
    pack = backup()
    pack.stop()
    assert pack.run() == 0 and pack.ranges == []
