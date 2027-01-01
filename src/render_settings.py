"""
src/render_settings.py
----------------------
Sidecar JSON describing how a mosaic was rendered.

Written next to the output as ``<stem>_settings.json`` so a render can be
repeated later. Kept free of GUI imports so it can be tested on its own.
"""
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def settings_path(output_path) -> Path:
    """Return the sidecar path for a mosaic written to *output_path*."""
    out = Path(output_path)
    return out.with_name(f"{out.stem}_settings.json")


def write_render_settings(
    output_path,
    *,
    input_path,
    resolution: str,
    tile_scale: float,
    shape: str,
    mirror: bool,
    edge_aware: bool,
    border_mode: bool,
    grout_preset: str | None,
    grout_level: int,
    grout_style: str,
    grout_color: str,
    blend_strength: float,
    tint_strength: float,
    grout_layout: int | None = None,
    photos: str = "all",
) -> Path:
    """Write the sidecar JSON for one render and return its path.

    ``borders.mode`` is ``"off"``, ``"gap"`` or ``"grout"``. The grout fields
    are present only for ``"grout"``: otherwise they had no effect on the image.
    """
    if grout_preset:
        borders = {
            "mode": "grout",
            "thickness": grout_preset,
            "level": grout_level,
            "style": grout_style,
            "color": grout_color,
        }
        if grout_level > 1 and grout_layout is not None:
            borders["group_layout"] = grout_layout
    else:
        borders = {"mode": "gap" if border_mode else "off"}

    data = {
        "input": str(Path(input_path).resolve()),
        "output": Path(output_path).name,
        "resolution": resolution,
        "tile_size_multiplier": tile_scale,
        "shape": shape,
        "photos": photos,
        "allow_mirror": mirror,
        "edge_aware": edge_aware,
        "borders": borders,
        "color_blend": blend_strength,
        "tile_tint": tint_strength,
    }
    path = settings_path(output_path)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    logger.info("Render settings written to %s", path)
    return path
