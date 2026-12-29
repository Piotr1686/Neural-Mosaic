"""Tests for the render-settings sidecar JSON (src/render_settings.py)."""
import json

import pytest

from src.render_settings import settings_path, write_render_settings


def _write(tmp_path, **overrides):
    kwargs = dict(
        input_path=tmp_path / "zdjęcie.jpg",
        resolution="8K",
        tile_scale=0.75,
        shape="penrose",
        mirror=False,
        edge_aware=True,
        border_mode=False,
        grout_preset=None,
        grout_level=1,
        grout_style="solid",
        grout_color="black",
        blend_strength=0.2,
        tint_strength=0.0,
    )
    kwargs.update(overrides)
    path = write_render_settings(tmp_path / "Mosaic_01.jpg", **kwargs)
    return path, json.loads(path.read_text(encoding="utf-8"))


def test_sidecar_sits_next_to_the_mosaic(tmp_path):
    path, _ = _write(tmp_path)
    assert path == tmp_path / "Mosaic_01_settings.json"
    assert path == settings_path(tmp_path / "Mosaic_01.jpg")


def test_every_render_parameter_is_recorded(tmp_path):
    _, data = _write(tmp_path)
    assert data["input"].endswith("zdjęcie.jpg")
    assert data["output"] == "Mosaic_01.jpg"
    assert data["resolution"] == "8K"
    assert data["tile_size_multiplier"] == 0.75
    assert data["shape"] == "penrose"
    assert data["allow_mirror"] is False
    assert data["edge_aware"] is True
    assert data["color_blend"] == 0.2
    assert data["tile_tint"] == 0.0


@pytest.mark.parametrize("border_mode,expected", [(False, "off"), (True, "gap")])
def test_borders_without_grout_drop_the_grout_fields(tmp_path, border_mode, expected):
    _, data = _write(tmp_path, border_mode=border_mode)
    assert data["borders"] == {"mode": expected}


def test_grout_borders_record_all_four_controls(tmp_path):
    _, data = _write(tmp_path, grout_preset="medium", grout_level=2,
                     grout_style="double", grout_color="white")
    assert data["borders"] == {
        "mode": "grout", "thickness": "medium", "level": 2,
        "style": "double", "color": "white",
    }


def test_group_layout_is_recorded_only_when_groups_are_outlined(tmp_path):
    for level, expected in ((1, None), (2, 3)):
        _, data = _write(tmp_path, grout_preset="thin", grout_level=level,
                         grout_layout=3)
        assert data["borders"].get("group_layout") == expected
