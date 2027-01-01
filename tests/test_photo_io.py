"""Phone photos the right way up, own photos in the library, choice of photos."""
import pickle

import numpy as np
import pytest
from PIL import Image

from src.engine_smart import SmartEngine
from src.indexer_smart import SmartIndexer, colour_grid
from src.library_dirs import is_own
from src.photo_io import ORIENTATION, OWN_SHORT_SIDE, PhotoImporter, open_photo, photos_in

RED, BLUE = (220, 20, 20), (20, 20, 220)


def _sideways(path, size=(90, 60)):
    """A photo stored lying down: upright it is red at the top, blue below."""
    w, h = size
    img = Image.new("RGB", size, BLUE)
    img.paste(RED, (0, 0, w // 2, h))        # left half becomes the top
    exif = Image.Exif()
    exif[ORIENTATION] = 6                    # "turn 90 degrees clockwise"
    img.save(path, exif=exif, quality=95)
    return path


def _near(pixel, colour):
    return max(abs(int(a) - b) for a, b in zip(pixel, colour)) < 25


def _is_upright(img):
    w, h = img.size
    return (h > w and _near(img.getpixel((w // 2, h // 8)), RED)
            and _near(img.getpixel((w // 2, h - h // 8)), BLUE))


def test_photo_opens_upright(tmp_path):
    assert _is_upright(open_photo(_sideways(tmp_path / "a.jpg")))


def test_photo_without_a_note_is_unchanged(tmp_path):
    Image.new("RGB", (90, 60), RED).save(tmp_path / "a.png")
    assert open_photo(tmp_path / "a.png").size == (90, 60)


def test_index_measures_the_upright_photo(tmp_path):
    grid = colour_grid(_sideways(tmp_path / "a.jpg"))
    assert _near(grid[0, 2], RED) and _near(grid[4, 2], BLUE)


@pytest.mark.parametrize("old_index", [False, True])
def test_mosaic_from_a_sideways_photo(tmp_path, old_index):
    """Both the target and the tiles; an old index keeps its tiles as stored."""
    library = tmp_path / "library"
    library.mkdir()
    _sideways(library / "tile.jpg", (300, 300))
    index = tmp_path / "index.pkl"
    SmartIndexer(library, index).run()
    if old_index:
        data = pickle.loads(index.read_bytes())
        del data["upright"]
        index.write_bytes(pickle.dumps(data))
    engine = SmartEngine(index)
    engine.settings["allow_mirror"] = False
    mosaic = engine.render_preview(_sideways(tmp_path / "in.jpg", (900, 600)),
                                   short_edge=200, shape_mode="square")
    assert mosaic.size == (200, 300)
    tile = mosaic.crop((0, 0, 100, 100))
    assert _near(tile.getpixel((75, 20)), BLUE if old_index else RED)
    assert _near(tile.getpixel((25, 80)), RED if old_index else BLUE)


def test_import_makes_small_upright_copies(tmp_path):
    src = _sideways(tmp_path / "IMG_1.jpg", (3000, 2000))
    before = src.read_bytes()
    job = PhotoImporter([src], tmp_path / "own")
    assert job.run() == 1
    copy, = (tmp_path / "own").iterdir()
    with Image.open(copy) as img:
        assert img.size == (OWN_SHORT_SIDE, OWN_SHORT_SIDE * 3 // 2)
        assert not img.getexif()             # no place or date of the photo either
        assert _is_upright(img.convert("RGB"))
    assert src.read_bytes() == before


def test_import_keeps_namesakes_and_skips_repeats(tmp_path):
    paths = []
    for folder, colour in (("a", RED), ("b", BLUE)):
        (tmp_path / folder).mkdir()
        paths.append(tmp_path / folder / "IMG_1.png")
        Image.new("RGB", (40, 30), colour).save(paths[-1])
    own = tmp_path / "own"
    assert PhotoImporter(paths, own).run() == 2
    again = PhotoImporter(paths + paths, own)
    assert again.run() == 0 and again.already == 4
    assert len(list(own.iterdir())) == 2
    with Image.open(next(own.iterdir())) as img:
        assert img.size == (40, 30)          # small photos are not enlarged


def test_import_goes_on_after_a_bad_file(tmp_path):
    (tmp_path / "bad.heic").write_bytes(b"not a photo")
    clear = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
    clear.save(tmp_path / "clear.png")
    seen = []
    job = PhotoImporter([tmp_path / "bad.heic", tmp_path / "clear.png"], tmp_path / "own")
    job.on_progress = lambda *a: seen.append(a)
    assert job.run() == 1 and job.failed == ["bad.heic"] and seen == [(1, 2), (2, 2)]
    copy, = (tmp_path / "own").iterdir()
    assert _near(open_photo(copy).getpixel((5, 5)), (255, 255, 255))


def test_folder_import_takes_subfolders_but_not_the_library(tmp_path):
    own = tmp_path / "own"
    for name in ("b.JPG", "a.png", "album/c.jpeg", "album/2024/d.heic",
                 "notes.txt", "._b.jpg", "own/copy.jpg"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(b"")
    found = [p.relative_to(tmp_path).as_posix() for p in photos_in(tmp_path, skip=own)]
    assert found == ["a.png", "b.JPG", "album/c.jpeg", "album/2024/d.heic"]
    assert photos_in(own, skip=own) == []


def test_stopped_import_adds_nothing(tmp_path):
    job = PhotoImporter([_sideways(tmp_path / "a.jpg")], tmp_path / "own")
    job.stop()
    assert job.run() == 0


@pytest.mark.parametrize("path,own", [
    ("data\\library_private\\tiles\\a.jpg", True),
    ("data/library_private/tiles/sub/a.jpg", True),
    ("C:\\x\\data\\library_private\\tiles\\a.jpg", True),
    ("data/library_packs/tiles/library_private.jpg", False),
    ("data\\library_public_2\\tiles\\a.jpg", False),
])
def test_own_photos_are_known_by_folder(path, own):
    assert is_own(path) is own


def _mixed_engine(tmp_path, folders=("library_private", "library_packs")):
    for folder, colour in zip(folders, (RED, BLUE)):
        tiles = tmp_path / "data" / folder / "tiles"
        tiles.mkdir(parents=True)
        for i in range(3):
            Image.new("RGB", (60, 60), colour).save(tiles / f"{i}.png")
    SmartIndexer(tmp_path / "data", tmp_path / "index.pkl").run()
    return SmartEngine(tmp_path / "index.pkl")


@pytest.mark.parametrize("choice,colour", [("own", RED), ("downloaded", BLUE)])
def test_mosaic_uses_only_the_chosen_photos(tmp_path, choice, colour):
    engine = _mixed_engine(tmp_path)
    Image.new("RGB", (300, 200), (120, 20, 120)).save(tmp_path / "in.png")
    part = engine.with_photos(choice)
    assert len(part.paths) == len(part.features) == len(part.grids) == 3
    for shape in ("square", "rectangle_3x1"):      # ready features and banks
        mosaic = np.asarray(part.render_preview(tmp_path / "in.png", 200, shape))
        assert _near(np.median(mosaic.reshape(-1, 3), axis=0), colour)
    assert engine.with_photos("all") is engine and len(engine.paths) == 6
    part.settings["edge_aware"] = True             # one set of settings
    assert engine.settings["edge_aware"]


def test_choice_without_photos_is_empty(tmp_path):
    engine = _mixed_engine(tmp_path, ("library_packs",))
    assert engine.with_photos("own").paths == []
    with pytest.raises(ValueError):
        engine.with_photos("mine")
