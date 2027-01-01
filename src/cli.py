"""
src/cli.py
----------
CLI entry point for Neural-Mosaic.

Usage:
    python -m src.cli render <input> --engine smart [options]
    python -m src.cli render <input> --engine typo  [options]
    python -m src.cli batch  <input_dir> <output_dir> --engine smart [options]
    python -m src.cli --help
    python -m src.cli render --help
    python -m src.cli batch  --help
"""
import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

_LOG_PATH = Path("logs/cli.log")

_RESOLUTIONS = ["2K", "4K", "8K", "16K"]
# Single source of truth for the shape list: the engine's SHAPE_MODES registry
# (adding a shape is a one-line edit there; the old hardcoded copy drifted).
from .engine_smart import shape_names as _shape_names
_SMART_SHAPES = _shape_names()
_GROUT_PRESETS = ["thin", "medium", "thick"]   # mirrors src.grout.PRESETS
from .grout import color_names as _grout_color_names
from .grout import style_names as _grout_style_names
from .font_groups import GROUP_LABELS
from .library_dirs import PHOTO_CHOICES
from .shape_groups import CLASSIC, layout_titles, resolve_layout
_GROUT_STYLES = _grout_style_names()
_GROUT_COLORS = _grout_color_names()
_TYPO_MODES = ["black_on_white", "white_on_black"]
_FONT_GROUPS = list(GROUP_LABELS)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def _setup_logging(verbose: bool) -> logging.Logger:
    _LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if verbose else logging.INFO
    fmt = "%(asctime)s  %(levelname)-8s  %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"
    logging.basicConfig(
        level=level,
        format=fmt,
        datefmt=datefmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(_LOG_PATH, encoding="utf-8"),
        ],
    )
    return logging.getLogger("cli")


# ---------------------------------------------------------------------------
# Argument parser helpers
# ---------------------------------------------------------------------------

def _add_engine_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--engine", required=True, choices=["smart", "typo"],
        help="Rendering engine: smart (photo tiles) | typo (font glyphs)",
    )
    p.add_argument(
        "--res", default="8K", choices=_RESOLUTIONS, metavar="RES",
        help="Output resolution — 2K / 4K / 8K / 16K  (default: 8K)",
    )
    p.add_argument(
        "--index", metavar="PATH",
        help=(
            "Pre-built index .pkl path. "
            "Defaults: data/smart_index.pkl (smart) | data/typo_index.pkl (typo)"
        ),
    )
    p.add_argument("--verbose", action="store_true", help="Enable debug-level logging")


def _add_smart_args(p: argparse.ArgumentParser) -> None:
    sg = p.add_argument_group("Smart engine options (--engine smart)")
    sg.add_argument(
        "--shape", default="square", choices=_SMART_SHAPES, metavar="SHAPE",
        help="Tile geometry (default: square). Choices: " + ", ".join(_SMART_SHAPES),
    )
    sg.add_argument(
        "--photos", default="all", choices=PHOTO_CHOICES, metavar="WHICH",
        help="Photos to use: all | own (data/library_private) | downloaded "
             "(everything else)  (default: all)",
    )
    sg.add_argument(
        "--scale", type=float, default=1.0, metavar="FLOAT",
        help="Tile size multiplier: 0.5 / 0.75 / 1.0 / 1.75 / 2.0  (default: 1.0)",
    )
    sg.add_argument("--border", action="store_true", help="Shrink tiles to leave a uniform dark gap (simple L1 border)")
    sg.add_argument(
        "--grout", default=None, choices=_GROUT_PRESETS, metavar="PRESET",
        help="Draw grout lines between tiles. "
             "Choices: " + ", ".join(_GROUT_PRESETS) + ". "
             "See --grout-level to outline groups of tiles instead.",
    )
    sg.add_argument(
        "--grout-level", type=int, default=1, choices=[1, 2, 3], metavar="N",
        help="Smallest structure to outline: 1 = every tile (default), "
             "2 = groups of tiles, 3 = super-groups only. At level 2 the "
             "super-groups get a thicker line.",
    )
    sg.add_argument(
        "--grout-layout", type=int, default=None, choices=[0, 1, 2, 3], metavar="N",
        help="How tiles are grouped at --grout-level 2 and 3: 1, 2 or 3, "
             "different for every shape (default: the shape's own default). "
             "0 = the classic grouping, only for " + ", ".join(CLASSIC) + ".",
    )
    sg.add_argument(
        "--grout-style", default="solid", choices=_GROUT_STYLES,
        metavar="STYLE",
        help="Stroke style for the grout lines (needs --grout). "
             "Choices: " + ", ".join(_GROUT_STYLES) + "  (default: solid).",
    )
    sg.add_argument(
        "--grout-color", default="black", choices=_GROUT_COLORS,
        metavar="COLOR",
        help="Base colour of the grout lines (needs --grout). "
             "Choices: " + ", ".join(_GROUT_COLORS) + "  (default: black).",
    )
    sg.add_argument(
        "--blend", type=float, default=0.0, metavar="FLOAT",
        help="Blend original image over mosaic, 0.0-0.4  (default: 0.0)",
    )
    sg.add_argument(
        "--tint", type=float, default=0.0, metavar="FLOAT",
        help="Tint each tile toward target sector colour, 0.0-0.4  (default: 0.0)",
    )
    sg.add_argument(
        "--mirror", action=argparse.BooleanOptionalAction, default=True,
        help="Allow horizontal tile mirroring (default: on). Use --no-mirror to disable.",
    )
    sg.add_argument(
        "--edge-aware", action="store_true", dest="edge_aware",
        help="Use edge-aware matching (requires 79-dim index built with edge features).",
    )
    sg.add_argument(
        "--save-used-tiles", action="store_true", dest="save_used_tiles",
        help="Write <stem>_used_tiles.json beside the mosaic (input for "
             "the hi-res upgrade tool src.tools.upgrade_tiles).",
    )


def _add_typo_args(p: argparse.ArgumentParser) -> None:
    tg = p.add_argument_group("Typo engine options (--engine typo)")
    tg.add_argument(
        "--mode", default="black_on_white", choices=_TYPO_MODES, metavar="MODE",
        help="Render style: black_on_white | white_on_black  (default: black_on_white)",
    )
    tg.add_argument(
        "--font-groups", nargs="+", choices=_FONT_GROUPS,
        default=None, metavar="GROUP", dest="font_groups",
        help="Font groups to use (default: all). Choices: " + ", ".join(_FONT_GROUPS),
    )
    tg.add_argument(
        "--variation", type=int, default=20, metavar="INT",
        help="Glyph density variation window +-N  (default: 20)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Neural-Mosaic -- command-line renderer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python -m src.cli render photo.jpg --engine smart --res 8K\n"
            "  python -m src.cli render photo.jpg --engine smart --res 16K"
            " --shape hexagon --blend 0.2\n"
            "  python -m src.cli render photo.jpg --engine typo --res 8K"
            " --mode white_on_black\n"
            "  python -m src.cli batch ./input ./output --engine smart --res 4K\n"
            "  python -m src.cli batch ./input ./output --engine smart --res 8K"
            " --pattern '*.png'\n"
            "  python -m src.cli dzi output/mosaic.jpg output/mosaic_dzi\n"
        ),
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # ── render ────────────────────────────────────────────────────────────
    rp = sub.add_parser(
        "render",
        help="Render a single mosaic from a source image",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    rp.add_argument("input", metavar="INPUT", help="Source image path (.jpg / .png)")
    rp.add_argument(
        "--output", metavar="PATH",
        help="Output file path. Auto-named as output/<stem>_<engine>_<res>_<ts>.ext if omitted.",
    )
    _add_engine_args(rp)
    _add_smart_args(rp)
    _add_typo_args(rp)

    # ── batch ─────────────────────────────────────────────────────────────
    bp = sub.add_parser(
        "batch",
        help="Render all images in a folder (skips already-rendered files)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    bp.add_argument("input_dir", metavar="INPUT_DIR", help="Directory with source images")
    bp.add_argument("output_dir", metavar="OUTPUT_DIR", help="Directory for rendered mosaics")
    bp.add_argument(
        "--pattern", default="*.jpg", metavar="GLOB",
        help="File glob pattern within INPUT_DIR (default: *.jpg)",
    )
    _add_engine_args(bp)
    _add_smart_args(bp)
    _add_typo_args(bp)

    # ── dzi ───────────────────────────────────────────────────────────────
    dp = sub.add_parser(
        "dzi",
        help="Build a Deep Zoom (DZI) pyramid from an existing mosaic image",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    dp.add_argument("input", metavar="INPUT", help="Source mosaic image (.jpg / .png)")
    dp.add_argument(
        "out_dir", metavar="OUT_DIR",
        help="Output directory for <stem>.html, <stem>.dzi and <stem>_files/ (created if missing)",
    )
    dp.add_argument(
        "--max-level", type=int, default=None, metavar="N", dest="max_level",
        help="Cap pyramid at level N (2^N px on longest side). Use 13 for ~8K.",
    )
    dp.add_argument(
        "--no-skip", action="store_true", dest="no_skip",
        help="Regenerate every tile even if it already exists (default: skip existing).",
    )
    dp.add_argument("--verbose", action="store_true", help="Enable debug-level logging")

    return parser


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _default_index(engine: str) -> Path:
    return Path("data") / f"{engine}_index.pkl"


def _validate_engine_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    index_path = Path(args.index) if args.index else _default_index(args.engine)
    if not index_path.exists():
        parser.error(
            f"Index not found: {index_path}\n"
            f"  Build it first:  python -m src.indexer_{args.engine}"
        )
    args.index = index_path

    if not (0.0 <= args.blend <= 0.4):
        parser.error("--blend must be in range [0.0, 0.4]")
    if not (0.0 <= args.tint <= 0.4):
        parser.error("--tint must be in range [0.0, 0.4]")
    if args.engine == "smart" and args.grout_layout is not None:
        if args.grout is None or args.grout_level == 1:
            parser.error("--grout-layout needs --grout and --grout-level 2 or 3")
        titles = layout_titles(args.shape)
        if args.grout_layout not in titles:
            parser.error(f"--grout-layout {args.grout_layout} is not available for "
                         f"{args.shape}; choices: "
                         + ", ".join(f"{n} = {t}" for n, t in titles.items()))
    if args.variation < 1:
        parser.error("--variation must be >= 1")


def _validate_render(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    input_path = Path(args.input)
    if not input_path.exists():
        parser.error(f"Input file not found: {input_path}")
    if not input_path.is_file():
        parser.error(f"Input path is not a file: {input_path}")
    args.input = input_path

    _validate_engine_args(args, parser)

    if args.output:
        out = Path(args.output)
    else:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = ".png" if args.engine == "typo" else ".jpg"
        out = Path("output") / f"{args.input.stem}_{args.engine}_{args.res}_{ts}{ext}"
    out.parent.mkdir(parents=True, exist_ok=True)
    args.output = out


def _validate_batch(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    input_dir = Path(args.input_dir)
    if not input_dir.exists():
        parser.error(f"Input directory not found: {input_dir}")
    if not input_dir.is_dir():
        parser.error(f"Not a directory: {input_dir}")
    args.input_dir = input_dir

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    args.output_dir = output_dir

    _validate_engine_args(args, parser)


def _validate_dzi(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    input_path = Path(args.input)
    if not input_path.exists():
        parser.error(f"Input file not found: {input_path}")
    if not input_path.is_file():
        parser.error(f"Input path is not a file: {input_path}")
    args.input = input_path

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    args.out_dir = out_dir


# ---------------------------------------------------------------------------
# Engine helpers (shared by render and batch)
# ---------------------------------------------------------------------------

def _load_smart_engine(args: argparse.Namespace, log: logging.Logger):
    from .engine_smart import SmartEngine
    log.info("Loading SmartEngine index: %s", args.index)
    engine = SmartEngine(index_path=str(args.index))
    if not engine.paths:
        log.error("Index loaded but contains no tiles — aborting.")
        sys.exit(1)
    engine = engine.with_photos(args.photos)
    if not engine.paths:
        log.error("The index has no photos for --photos %s. Add some, then run: "
                  "python -m src.indexer_smart", args.photos)
        sys.exit(1)
    engine.settings["allow_mirror"] = args.mirror
    engine.settings["edge_aware"] = args.edge_aware
    log.info("SmartEngine ready. Tiles: %d", len(engine.paths))
    return engine


def _load_typo_engine(args: argparse.Namespace, log: logging.Logger):
    from .engine_typo import TypoEngine
    groups = args.font_groups
    log.info("Loading TypoEngine index: %s  groups=%s", args.index, groups or "all")
    engine = TypoEngine(index_path=str(args.index), selected_groups=groups)
    if not engine.library:
        log.error("Index loaded but contains no glyphs — try adding more font groups.")
        sys.exit(1)
    log.info("TypoEngine ready. Glyphs: %d", len(engine.library))
    return engine


def _render_smart(engine, input_path: Path, output_path: Path, args: argparse.Namespace) -> None:
    engine.create_mosaic(
        input_path,
        output_path,
        args.res,
        args.shape,
        tile_scale=args.scale,
        border_mode=args.border,
        blend_strength=args.blend,
        tint_strength=args.tint,
        grout_preset=args.grout,
        grout_level=args.grout_level,
        grout_style=args.grout_style,
        grout_color=args.grout_color,
        grout_layout=args.grout_layout,
        save_used_tiles=args.save_used_tiles,
    )


def _render_typo(engine, input_path: Path, output_path: Path, args: argparse.Namespace) -> None:
    engine.process(
        input_path,
        output_path,
        res_key=args.res,
        mode=args.mode,
        scale=args.scale,
        variation=args.variation,
    )


# ---------------------------------------------------------------------------
# render subcommand
# ---------------------------------------------------------------------------

def _run_render(args: argparse.Namespace, log: logging.Logger) -> None:
    log.info("=== Neural-Mosaic CLI  render ===")
    log.info("  Input  : %s", args.input)
    log.info("  Engine : %s | Res: %s", args.engine, args.res)
    log.info("  Output : %s", args.output)

    if args.engine == "smart":
        log.info(
            "  Shape=%s  Scale=%.2f  Border=%s  Grout=%s  Blend=%.2f  Tint=%.2f"
            "  Mirror=%s  EdgeAware=%s",
            args.shape, args.scale, args.border,
            (f"{args.grout}/L{args.grout_level}{_layout_tag(args)}"
             f"/{args.grout_style}/{args.grout_color}") if args.grout else "off",
            args.blend, args.tint, args.mirror, args.edge_aware,
        )
        engine = _load_smart_engine(args, log)
        log.info("Rendering...")
        _render_smart(engine, args.input, args.output, args)
    else:
        log.info(
            "  Mode=%s  Scale=%.2f  Variation=%d  Groups=%s",
            args.mode, args.scale, args.variation,
            args.font_groups or "all",
        )
        engine = _load_typo_engine(args, log)
        log.info("Rendering...")
        _render_typo(engine, args.input, args.output, args)

    log.info("Done. Saved to: %s", args.output)


# ---------------------------------------------------------------------------
# batch subcommand
# ---------------------------------------------------------------------------

def _layout_tag(args: argparse.Namespace) -> str:
    """``-G<n>`` for the group layout in use; empty when it has no effect.

    The classic layout stays untagged: files rendered before layouts existed
    show exactly that, so skip-if-exists keeps recognising them.
    """
    if getattr(args, "grout_level", 1) == 1:
        return ""
    layout = resolve_layout(args.shape, getattr(args, "grout_layout", None))
    return f"-G{layout}" if layout else ""


def _batch_output_path(output_dir: Path, stem: str, args: argparse.Namespace) -> Path:
    ext = ".png" if args.engine == "typo" else ".jpg"
    if args.engine == "smart":
        suffix = f"_{args.shape}"
        if getattr(args, "photos", "all") != "all":
            suffix += f"_{args.photos}"
        if getattr(args, "grout", None):
            suffix += f"_grout-{args.grout}"
            # level/style/colour in the name only when not the default, so
            # existing batch outputs keep matching skip-if-exists
            if getattr(args, "grout_level", 1) != 1:
                suffix += f"-L{args.grout_level}{_layout_tag(args)}"
            if getattr(args, "grout_style", "solid") != "solid":
                suffix += f"-{args.grout_style}"
            if getattr(args, "grout_color", "black") != "black":
                suffix += f"-{args.grout_color}"
    else:
        suffix = f"_{args.mode}"
    return output_dir / f"{stem}_{args.engine}_{args.res}{suffix}{ext}"


def _run_batch(args: argparse.Namespace, log: logging.Logger) -> None:
    log.info("=== Neural-Mosaic CLI  batch ===")
    log.info("  Input dir  : %s", args.input_dir)
    log.info("  Output dir : %s", args.output_dir)
    log.info("  Pattern    : %s", args.pattern)
    log.info("  Engine     : %s | Res: %s", args.engine, args.res)

    sources = sorted(args.input_dir.glob(args.pattern))
    if not sources:
        log.warning("No files match pattern '%s' in %s", args.pattern, args.input_dir)
        return
    log.info("Found %d file(s).", len(sources))

    if args.engine == "smart":
        engine = _load_smart_engine(args, log)
        render_fn = _render_smart
    else:
        engine = _load_typo_engine(args, log)
        render_fn = _render_typo

    done = skipped = failed = 0

    for i, src in enumerate(sources, 1):
        out = _batch_output_path(args.output_dir, src.stem, args)

        if out.exists() and out.stat().st_size > 0:
            log.info("[%d/%d] SKIP (exists): %s", i, len(sources), out.name)
            skipped += 1
            continue

        log.info("[%d/%d] Rendering: %s -> %s", i, len(sources), src.name, out.name)
        try:
            render_fn(engine, src, out, args)
            log.info("[%d/%d] OK: %s", i, len(sources), out.name)
            done += 1
        except Exception as exc:
            log.error("[%d/%d] FAILED: %s  (%s)", i, len(sources), src.name, exc)
            failed += 1

    log.info(
        "Batch complete. done=%d  skipped=%d  failed=%d",
        done, skipped, failed,
    )
    if failed:
        sys.exit(1)


# ---------------------------------------------------------------------------
# dzi subcommand
# ---------------------------------------------------------------------------

def _run_dzi(args: argparse.Namespace, log: logging.Logger) -> None:
    from .tools.make_dzi import make_dzi

    log.info("=== Neural-Mosaic CLI  dzi ===")
    log.info("  Input    : %s", args.input)
    log.info("  Out dir  : %s", args.out_dir)
    log.info("  MaxLevel : %s | SkipExisting: %s", args.max_level, not args.no_skip)

    page = make_dzi(
        args.input, args.out_dir,
        max_level_cap=args.max_level,
        skip_existing=not args.no_skip,
    )
    log.info("Done. Open in a browser: %s", page)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    log = _setup_logging(getattr(args, "verbose", False))

    if args.command == "render":
        _validate_render(args, parser)
        _run_render(args, log)
    elif args.command == "batch":
        _validate_batch(args, parser)
        _run_batch(args, log)
    elif args.command == "dzi":
        _validate_dzi(args, parser)
        _run_dzi(args, log)


if __name__ == "__main__":
    main()
