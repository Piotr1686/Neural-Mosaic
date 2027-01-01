"""Group layouts: every shape, every layout, against a rasterised ground truth."""
import cv2
import numpy as np
import pytest
from PIL import Image
from scipy.ndimage import distance_transform_edt

import src.shape_groups as sg
from src.engine_smart import SmartEngine, shape_names

W, H, S = 700, 560, 36
CASES = [(n, k) for n in shape_names() for k in sg.layout_titles(n)]


def _engine():
    return SmartEngine.__new__(SmartEngine)


def _seams(labels):
    """True where two different labels touch."""
    out = np.zeros(labels.shape, bool)
    for a, b, at in ((labels[:, 1:], labels[:, :-1], np.s_[:, 1:]),
                     (labels[1:], labels[:-1], np.s_[1:])):
        out[at] |= (a != b) & (a >= 0) & (b >= 0)
    return out


def test_every_shape_has_a_default_and_three_layouts():
    assert set(sg.DEFAULT_LAYOUT) == set(shape_names())
    assert set(sg.CLASSIC) == set(SmartEngine._HIERARCHICAL_GROUT)
    for shape in shape_names():
        titles = sg.layout_titles(shape)
        assert {1, 2, 3} <= set(titles), shape
        assert (0 in titles) == (shape in sg.CLASSIC), shape
        assert sg.resolve_layout(shape) in titles


def test_unknown_layout_is_refused():
    with pytest.raises(ValueError):
        sg.resolve_layout("cairo", 0)             # cairo has no classic grouping
    with pytest.raises(ValueError):
        sg.resolve_layout("square", 9)


@pytest.mark.parametrize("shape,layout", CASES)
def test_groups_nest_and_outlines_follow_them(shape, layout):
    polys, g2, g3 = _engine()._group_cells(shape, W, H, S, layout)
    assert len(polys) == len(g2) == len(g3)
    n2, n3 = len(np.unique(g2)), len(np.unique(g3))
    assert n3 < n2 < len(polys)
    assert len(np.unique(np.c_[g2, g3], axis=0)) == n2, "a group spans super-groups"

    edges = sg.group_edges(polys, g2, g3, W, H, S)
    cell = np.full((H, W), -1, np.int32)
    for i, p in enumerate(polys):
        cv2.fillPoly(cell, [np.rint(np.array(p) * 16).astype(np.int32)], i, shift=4)
    inside = np.zeros((H, W), bool)               # seams ON the frame edge are moot
    inside[5:-5, 5:-5] = True
    for ids, levels in ((g3, (3,)), (g2, (2, 3))):
        ids = np.unique(ids, return_inverse=True)[1].ravel()
        truth = _seams(np.where(cell >= 0, ids[cell], -1))
        drawn = np.zeros((H, W), np.uint8)
        for level in levels:
            for seg in edges[level]:
                cv2.line(drawn, *np.rint(np.array(seg) * 16).astype(int).tolist(),
                         1, 1, shift=4)
        if not truth.any():
            continue
        missed = truth & inside & (distance_transform_edt(drawn == 0) > 3)
        stray = (drawn > 0) & inside & (distance_transform_edt(~truth) > 3)
        assert missed.sum() <= .01 * truth.sum()
        assert stray.sum() <= .03 * max(1, (drawn > 0).sum())


def test_layout_changes_group_outlines_but_not_tile_outlines():
    base = Image.new("RGB", (400, 320), (200, 200, 200))

    def grout(level, layout):
        return np.asarray(_engine().overlay_grout(base, "cairo", 0.3, "medium",
                                                  level=level, layout=layout))
    assert not np.array_equal(grout(2, 1), grout(2, 2))
    assert np.array_equal(grout(2, None), grout(2, sg.DEFAULT_LAYOUT["cairo"]))
    assert np.array_equal(grout(1, 1), grout(1, 2))
    groups, supers = ((grout(n, 1) < 100).mean() for n in (2, 3))
    assert groups > supers > 0


def test_labels_are_reproducible():
    for shape in ("voronoi", "spectre", "girih", "sunflower_grande"):
        a, b = (_engine()._group_cells(shape, W, H, S, 3) for _ in range(2))
        assert np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])
