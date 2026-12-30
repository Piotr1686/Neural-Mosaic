"""Live border preview: scheme drawn without an index, grout restyled on top."""
import threading

import numpy as np
import pytest
from PIL import Image

from src.engine_smart import SmartEngine, shape_names
from src.grout_preview import scheme_image, view_zoom
from src.preview import PreviewRenderer

SMALL = (240, 180)


def _px(img):
    return np.asarray(img)


@pytest.mark.parametrize("shape", shape_names())
def test_every_shape_has_a_scheme_without_an_index(shape):
    img = scheme_image(shape, tile_scale=0.5, size=SMALL)
    assert img.size == SMALL
    # Several tiles of different colours, not a blank canvas.
    assert len(np.unique(_px(img).reshape(-1, 3), axis=0)) > 2


def test_borders_change_the_scheme():
    off = _px(scheme_image("penrose", size=SMALL))
    gap = _px(scheme_image("penrose", border_mode=True, size=SMALL))
    grout = _px(scheme_image("penrose", grout_preset="thick",
                             grout_color="white", size=SMALL))
    assert not np.array_equal(off, gap)
    assert not np.array_equal(off, grout)
    # Restyling must not leak into the cached tile layer.
    assert np.array_equal(off, _px(scheme_image("penrose", size=SMALL)))


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    e = SmartEngine(index_path="__none__.pkl")
    tmp = tmp_path_factory.mktemp("overlay_lib")
    paths, feats = [], []
    for i in range(12):
        img = Image.new("RGB", (60, 60), (20 * i, 255 - 20 * i, 120))
        p = tmp / f"tile_{i}.png"
        img.save(p)
        paths.append(str(p))
        feats.append(e._compute_sector_feature(img, edge_aware=True))
    e.paths = paths
    e.features = np.array(feats, dtype=np.float32)
    e.settings = {"allow_mirror": False, "edge_aware": False,
                  "freq_penalty": 30.0, "freq_tolerance_de": 2.0}
    e._neighbors_cache = {}
    e._neighbors_lock = threading.Lock()
    return e


@pytest.mark.parametrize("shape,level", [("square", 2), ("penrose", 1),
                                         ("scales", 1), ("kites", 3)])
def test_overlay_equals_a_render_with_grout(engine, shape, level):
    target = Image.new("RGB", (320, 240), (90, 130, 170))
    base = engine._do_render(target, shape, 0.5)
    full = engine._do_render(target, shape, 0.5, grout_preset="medium",
                             grout_level=level, grout_style="neon")
    over = engine.overlay_grout(base, shape, 0.5, "medium", level=level,
                                style="neon")
    assert np.array_equal(_px(over), _px(full))
    assert not np.array_equal(_px(over), _px(base)), "overlay changed nothing"


@pytest.mark.parametrize("shape,portrait", [("square", False), ("kites", True)])
def test_preview_and_export_keep_the_requested_edges(engine, tmp_path, shape, portrait):
    # 1920 / 352 * 352 is just below 1920 in floating point.
    pixels = np.zeros((165, 352, 3), dtype=np.uint8)
    pixels[:, 176:] = 255
    if portrait:
        pixels = pixels.transpose(1, 0, 2)
    source, output = tmp_path / "contrast.png", tmp_path / "mosaic.png"
    Image.fromarray(pixels).save(source)
    options = dict(shape_mode=shape, tile_scale=2.0, grout_preset="medium")
    preview = engine.render_preview(source, short_edge=900, **options)
    engine.create_mosaic(source, output, "2K", **options)
    expected = (900, 1920) if portrait else (1920, 900)
    with Image.open(output) as final:
        assert preview.size == final.size == expected
        np.testing.assert_array_equal(_px(preview), _px(final))


def test_serial_renderer_skips_jobs_superseded_while_waiting():
    renderer = PreviewRenderer(serial=True)
    renderer.DEBOUNCE_S = 0.01
    started, release, done = (threading.Event() for _ in range(3))
    ran = []

    def slow():
        started.set()
        release.wait(5.0)
        ran.append("first")

    renderer.request_job(slow, ran.append, ran.append)
    assert started.wait(5.0)
    renderer.request_job(lambda: ran.append("middle"), ran.append, ran.append)
    threading.Event().wait(0.1)      # "middle" is now queued behind "first"
    renderer.request_job(lambda: "last", lambda r: (ran.append(r), done.set()),
                         ran.append)
    release.set()
    assert done.wait(5.0)
    assert ran == ["first", "last"]


def test_request_job_delivers_only_the_newest():
    renderer = PreviewRenderer()
    renderer.DEBOUNCE_S = 0.01
    started, release, done = (threading.Event() for _ in range(3))
    got = []

    def slow():
        started.set()
        release.wait(5.0)
        return "old"

    renderer.request_job(slow, got.append, got.append)
    assert started.wait(5.0)
    renderer.request_job(lambda: "new", lambda r: (got.append(r), done.set()),
                         got.append)
    assert done.wait(5.0)
    release.set()
    threading.Event().wait(0.2)
    assert got == ["new"]


def test_scheme_zoom_keeps_the_base_view_and_follows_tile_size():
    zooms = [view_zoom(s) for s in (0.5, 0.75, 1.0, 1.75, 2.0)]
    assert zooms[2] == 1.0
    assert zooms == sorted(set(zooms))
    # The smallest step must fit at least two 9x9 super-groups each way.
    assert min(720, 600) / SmartEngine._base_tile_px(zooms[0]) >= 18
