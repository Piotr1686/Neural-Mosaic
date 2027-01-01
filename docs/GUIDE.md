# User guide

**English** · [Polski](GUIDE.pl.md)

Everything Neural-Mosaic can do, step by step. New here? Start with the [README](../README.md).

- [Features](#features)
- [Building the Tile Library](#building-the-tile-library)
- [Workflow Inside the GUI](#workflow-inside-the-gui)
- [CLI Usage](#cli-usage)
- [Configuration](#configuration)
- [Print Size Guide](#print-size-guide)
- [Use Cases](#use-cases)
- [Requirements](#requirements)
- [Troubleshooting](#troubleshooting)
- [Known Limitations](#known-limitations)

---

## Features

Neural-Mosaic is a standalone desktop tool with two independent creative engines, both reachable from a single dark-themed GUI plus a headless CLI. Load an image, configure a handful of options, and click **Render** — the work runs in a background thread while the interface stays responsive.

### Smart Photo Mosaic

Reconstructs the target image by tiling it with photographs from your library. Matching is done in **CIE-LAB colour space** using a 5×5 regional grid per tile (75 dimensions), which preserves both overall hue and local colour transitions. Every sector is compared with every tile in the library, as one large matrix product on the CPU, so the best match is never missed.

| Control | Options |
|---|---|
| Output resolution | 2K · 4K · 8K · **16K** |
| Photos in the Mosaic | All · my own only · downloaded only — see [Building the Tile Library](#building-the-tile-library) |
| Tile size multiplier | 0.5 · 0.75 · 1.0 · 1.75 · 2.0 |
| Tile shape | **47 tilings** — see [the full list](#tile-shapes) below |
| Allow Mirroring | Horizontally flips tiles on the fly, doubling the effective library without using extra disk |
| Tile Borders | Off · uniform gap · grout lines (`thin` / `medium` / `thick`) in 12 stroke styles and a choice of colours |
| Outline level | Each tile · Groups · Super-groups — see [Tile groups](#tile-groups) |
| Color Blend | 0%–40% — blends the original photo over the mosaic for softer transitions |
| Tile Tint | 0%–40% — shifts each tile toward the target sector mean for tighter colour accuracy |

The **`kites`** shape splits each flat-topped hexagon into 6 kites and renders every kite as its own photo (deltoidal trihexagonal grid). The **`spectre`** shape tiles the image with the aperiodic monotile from 2023, always in one handedness — see [Tech Highlights](ENGINEERING.md#tech-highlights).

#### Tile shapes

All **47 tilings** partition the frame exactly — no gaps, no overlaps — and each is pinned by pixel-exact golden tests. The single source of truth is `SHAPE_MODES` in `src/engine_smart.py`; list them at runtime with `python -c "from src.engine_smart import shape_names; print(shape_names())"`.

| Family | Shapes |
|---|---|
| **Lattices** (12) | `square` · `rectangle_3x1` · `brick_wall` · `hexagon` · `hexagon_romb` · `romb` · `triangle` · `stagger_tri` · `scales` · `braid` · `weave` · `moire` |
| **Classical tessellations** (15) | `cairo` · `floret` · `pinwheel` · `trunc_hex` · `trunc_square` · `rhombitrihex` · `pythagorean` · `kites` · `truchet` · `truchet_hex` · `voderberg` · `escher_hex` · `puzzle_classic` · `puzzle_hex` · `puzzle_ribbon` |
| **Aperiodic / quasicrystal** (6) | `spectre` · `penrose` · `penrose_p2` · `ammann_beenker` · `girih` · `gereh` |
| **Fractal** (6) | `sierpinski` · `koch_island` · `koch_snowflake` · `dragon` · `gosper` · `rosette_fractal` |
| **Radial & organic** (8) | `voronoi` · `pebbles` · `phyllotaxis` · `nautilus` · `rosette` · `poincare` · `sunflower_grande` · `sunflower_grande_inverse` |

#### Tile groups

Grout does not have to follow every tile. In **every one of the 47 shapes** the tiles can be gathered into **groups** and **super-groups**, and the grout can outline just those: flowers of seven in `hexagon`, supertiles in `spectre`, spiral arms in the sunflowers.

- **Layouts.** Each shape offers three ways of grouping its tiles; `square`, `triangle`, `hexagon`, `kites`, `poincare` and `penrose` also keep their classic one. The GUI shows them as clickable miniatures and remembers your choice for each shape.
- **Preview.** The shape scheme zooms with the tile size, so whole super-groups fit in view. **Colour groups** paints groups instead of single tiles, and five colour palettes are available.
- **Language.** English, Polish, German and Spanish, switched while the program runs (*Appearance & Language…*).
- **Background.** *Appearance & Language…* offers five window themes with a spectre-tile pattern.

**Anti-repetition system.** A photograph is not used twice within a few tiles of itself, and a frequency penalty that grows with every reuse favours photos not used yet. Together they keep single photographs from dominating the composition (details in [How It Works](ENGINEERING.md#how-it-works)).

### Symbol Mosaic (Typo)

Reconstructs the target using typographic glyphs instead of photographs. Each cell is replaced by a character whose **normalised ink density** best matches the local brightness. The glyph set spans **seven font groups** and a wide range of Unicode scripts.

| Control | Options |
|---|---|
| Output resolution | 4K · 8K · **16K** (the CLI also accepts 2K) |
| Symbol size multiplier | 0.5 · 0.75 · 1.0 · 1.75 · 2.0 |
| Style mode | `black_on_white` · `white_on_black` |
| Font groups | CJK · Ancient · Symbols · Latin · Decorative · Handwriting · Other |

Font scanning is one click in the GUI (or `python -m src.indexer_typo`). All bundled fonts live in `assets/fonts/` under the SIL Open Font License 1.1 or Apache License 2.0 (texts in `assets/fonts/licenses/`).

| Group | `--font-groups` code | Scripts / fonts |
|---|---|---|
| **CJK** | `A_cjk` | Noto Sans/Serif JP·SC·KR·TC, Sawarabi Mincho, M PLUS — Hanzi, Kana, Hangul |
| **Ancient & Exotic** | `B_ancient` | Egyptian & Anatolian hieroglyphs, cuneiform, Linear A/B, Phoenician, runic, Ogham, … |
| **Symbols & Geometric** | `C_symbols` | Noto Math, Music, Emoji, Symbols, Yarndings |
| **Latin Clean** | `D_latin_clean` | Noto Sans, IBM Plex Mono, JetBrains Mono, Inconsolata, Space Mono |
| **Decorative / Display** | `E_decorative` | Creepster, Monoton, Matemasie, Bitcount, Danfo, Splash |
| **Handwriting / Script** | `F_handwriting` | Dancing Script, Sacramento, Tangerine, Allura, Pinyon |
| **Other** | `G_uncategorized` | Arabic, Bengali, Sinhala |
| **Your fonts** | `H_own` | Fonts you add yourself |

The CJK, Ancient, Symbols and Other groups use only their own characters: the plain Latin letters and digits those fonts also carry are left out.

### Tile Library Browser

The **Tile Library** tab lets you inspect, filter and curate the collection before rendering.

| Feature | Details |
|---|---|
| Thumbnail grid | Lazy-loaded 120 px previews, paginated (200 per page, "Load More"), cached on first load |
| Filters | **Lightness** (Dark / Mid / Bright), **Texture** (Flat / Textured), **Filename** substring |
| Sort | Name A–Z / Z–A, Newest first, Oldest first |
| LAB Coverage Map | matplotlib popup: a\*–b\* hex-bin gamut coverage + PCA diversity scatter for the full index |
| Tile selection | Click any tile to mark it (highlighted in the theme colour); click again to deselect |
| Export Bad Tiles | Saves selected filenames to `data/library_*/excluded.txt` — idempotent, safe to re-run |

`excluded.txt` is read by future index rebuilds to skip known-bad tiles without deleting the originals.

### Manual Preview

Both the **Smart Photo Mosaic** and **Symbol Mosaic** tabs have a preview pane on the right. A photo is only rendered **on demand**, when you click **Generate Preview**; changing options never starts a render by itself. What does appear at once is free of matching: picking a tile shape draws its tiling scheme with the current borders, and ticking a font group shows random glyphs from it.

- Three preview sizes: ¼, ½ (default) and Full — 450, 900 and 1,800 px on the short edge; the full-resolution render is unaffected
- Borders can be restyled on top of a finished preview without matching the photos again
- Rapid changes are debounced (300 ms), so only the last one is drawn

---

## Building the Tile Library

A mosaic is only as good as its photos: a few thousand varied ones are enough to start.

**Photo packs (recommended).** Click **Photo Pack** in the sidebar, or:

```bash
python -m src.photo_packs 5000               # or 20000
python -m src.photo_packs 5000 --free-only   # only licences that allow commercial use
```

The packs are lists of photos from the public [COCO](https://cocodataset.org/) dataset, chosen so that their colours match what real photos actually contain; the files come from COCO's own server (about 0.75 GB for 5,000 photos, 3 GB for 20,000) into `data/library_packs/`. Photos you already have are skipped, and the GUI builds the index at the end. If a photo is gone from the server, the program takes one with similar colours instead: every photo on the list has two such spares.

> **Licences.** By default about 60% of the photos in a pack have *non-commercial* Creative Commons licences: fine for private prints, not for anything you sell or advertise with. **Free licences only** (`--free-only`) leaves them out. `data/library_packs/LICENCES.csv` lists the licence and the author's page of every photo.

**Your own photos.** Click **Import Your Photos…** to pick single files, or **Import a Whole Folder…** to take a folder with all its subfolders, then **Update / Create Index**. The program puts copies in `data/library_private/tiles/`: turned the right way up, at most 640 px on the short side, without the place and date stored in the original. Originals are never changed, and a photo that is already there is not added twice. Files dropped into that folder by hand work too, but keep their full size. iPhone HEIC files cannot be read; save them as JPEG first.

**Which photos to use.** **Photos in the Mosaic** (`--photos`) limits a mosaic to **My own photos only** (the folder above) or **Downloaded photos only** (everything else). One index covers all of them, so switching needs no new index.

**Museum & open art.** A polite downloader for CC0 and public-domain images from Openverse, the Metropolitan Museum, the Art Institute of Chicago, NASA, the Cleveland Museum of Art and Wikimedia Commons, in `starter` / `public` / `extended` sizes. Command line only. An Openverse key (optional, raises rate limits) goes in `.env`.

```bash
python -m src.downloader_v2 starter
```

To shrink oversized photos and drop corrupt files (this **overwrites** the files in the library): `python -m src.optimizer`.

---

## Workflow Inside the GUI

### Smart Photo Mosaic

1. **Sidebar → "Update / Create Index"** — scans every configured tile-library directory (`data/library_*/tiles/` and the legacy `data/tiles/`, defined in `src/library_dirs.py`) and builds `data/smart_index.pkl`. Run once after adding photos; later loads take seconds.
2. **Sidebar → "Load Smart Index"** — loads the pre-built index into memory.
3. **Tab: Smart Photo Mosaic** — select the input image, choose resolution, tile shape and options. Click **Generate Preview** for a quick proof.
4. **Sidebar → "Set Output Folder"** + optionally a **Project Name**.
5. Click **RENDER SMART MOSAIC**. Progress is logged live in the sidebar console. The file is saved as `<ProjectName>_Smart_<timestamp>.jpg`.

### Symbol Mosaic (Typo)

1. **Tab: Symbol Mosaic → "Update / Create Font Index"** — indexes every bundled font and your own. **"Add Your Fonts..."** copies `.ttf`/`.otf` files to `data/fonts/` and indexes them at once.
2. **"Load Typo Index (Fast)"** — loads the font index, and creates it the first time (about 10 seconds); the status label shows how many symbols are ready.
3. Select the input image, choose resolution, symbol size, font groups and style mode. No group is ticked at start; ticking one shows random glyphs from it. Click **Generate Preview** for a proof.
4. Click **RENDER SYMBOL MOSAIC**. The file is saved as `<ProjectName>_Symbol_<timestamp>.png`.

### A mosaic to zoom into (DZI)

1. **Tab: Smart Photo Mosaic → "Export Deep Zoom (DZI)..."** — choose a finished mosaic (also a symbol one) and a folder.
2. The folder receives three things: `<name>.html`, the page to open; `<name>_files/`, the picture in pieces; and `<name>.dzi`, a description for other Deep Zoom viewers, which the page itself does not need.
3. Double-click `<name>.html`. The viewer is inside the page, so it works without the internet. Do not rename or move the `_files` folder away from it.

**Putting it on the web.** Upload the `.html` file and the `_files` folder together. A free way is [GitHub Pages](https://pages.github.com/): create a public repository, upload both, and turn Pages on in the repository's settings. The address ends with the name of your `.html` file. Anyone who knows the address can see the picture, so ask the people in it first.

**Size.** A 16K mosaic becomes a few thousand small files, about 55 MB in the one measured. Exporting again to the same folder skips the pieces that are already there; after changing a mosaic but not its name, choose an empty folder.

### Tile Library

1. **Tab: Tile Library → Refresh** — scans all library directories and loads thumbnails lazily (paginated; cached in `data/.thumbs/`).
2. Filter by **Lightness**, **Texture** or filename substring. The counter shows matches out of the total.
3. Click **LAB Coverage Map** for the colour-gamut + PCA-diversity popup.
4. Click tiles to **select** (highlighted in the theme colour). With at least one selected, **Export Bad Tiles...** becomes active and appends them to `data/library_*/excluded.txt` (idempotent).

---

## CLI Usage

For headless rendering, scripted pipelines or batch jobs, Neural-Mosaic ships a CLI in `src/cli.py`. Both engines and all options are exposed; prerequisites (a built index and a tile/font library) are the same as the GUI.

### `render` — single image

```bash
# Smart photo mosaic at 8K, default square tiles
python -m src.cli render input/portrait.jpg --engine smart --res 8K

# Smart mosaic at 16K with hexagon tiles, soft blend, mirror disabled
python -m src.cli render input/portrait.jpg --engine smart --res 16K \
  --shape hexagon --blend 0.2 --tint 0.15 --no-mirror

# Outline groups of hexagons (layout 2 = flowers of 7) instead of single tiles
python -m src.cli render input/portrait.jpg --engine smart --res 8K \
  --shape hexagon --grout medium --grout-level 2 --grout-layout 2

# Symbol mosaic at 8K, white-on-black, restricted to CJK + Symbol fonts
python -m src.cli render input/portrait.jpg --engine typo --res 8K \
  --mode white_on_black --font-groups A_cjk C_symbols
```

Outputs default to `output/<stem>_<engine>_<res>_<timestamp>.{jpg|png}`. Override with `--output PATH`.

### `batch` — whole folder, idempotent

```bash
# Render every *.jpg in ./input/ to ./output/ at 4K
python -m src.cli batch ./input ./output --engine smart --res 4K

# Custom glob pattern
python -m src.cli batch ./input ./output --engine smart --res 8K --pattern '*.png'
```

Batch output names are **timestamp-free** — `{stem}_{engine}_{res}_{shape|mode}.ext` — so re-running the same command skips already-rendered files. Failed renders are logged and the run exits with code `1`.

### `dzi` — zoomable web version

```bash
# Turn a finished mosaic into a web page with a Deep Zoom pyramid
python -m src.cli dzi output/mosaic.jpg ./my_site/tiles
```

### Common options

| Option | Engine | Default | Notes |
|---|---|---|---|
| `--engine {smart,typo}` | both | required | Which renderer to use |
| `--res {2K,4K,8K,16K}` | both | `8K` | Output resolution |
| `--index PATH` | both | `data/<engine>_index.pkl` | Override index location |
| `--shape SHAPE` | smart | `square` | Any of the [47 tilings](#tile-shapes) |
| `--photos {all,own,downloaded}` | smart | `all` | Use all photos, only your own, or only the downloaded ones |
| `--scale FLOAT` | both | `1.0` | Tile/glyph size multiplier (0.5–2.0) |
| `--blend FLOAT` | smart | `0.0` | Original-over-mosaic blend, 0.0–0.4 |
| `--tint FLOAT` | smart | `0.0` | Tile tint toward sector colour, 0.0–0.4 |
| `--border` | smart | off | Leave a uniform dark gap between tiles |
| `--grout {thin,medium,thick}` | smart | off | Draw grout lines between tiles |
| `--grout-level {1,2,3}` | smart | `1` | Outline every tile, [groups](#tile-groups), or super-groups only |
| `--grout-layout {0,1,2,3}` | smart | per shape | Which grouping to use at level 2 and 3 (`0` = classic, six shapes only) |
| `--grout-style STYLE` | smart | `solid` | Stroke style of the grout |
| `--grout-color COLOR` | smart | `black` | Colour of the grout |
| `--no-mirror` | smart | mirror on | Disable horizontal tile mirroring |
| `--edge-aware` | smart | off | Use the 4 edge-luminance features when matching (index is always 79-dim; mutually exclusive with mirroring) |
| `--save-used-tiles` | smart | off | Also write the list of photos used, as JSON |
| `--mode {black_on_white,white_on_black}` | typo | `black_on_white` | Symbol render mode |
| `--font-groups GROUP ...` | typo | all | Subset: `A_cjk` · `B_ancient` · `C_symbols` · `D_latin_clean` · `E_decorative` · `F_handwriting` · `G_uncategorized` |
| `--variation INT` | typo | `20` | Glyph density window |
| `--verbose` | both | off | Debug-level logging |

Logs go to `logs/cli.log` as well as stdout. Run `python -m src.cli --help` (or `render --help` / `batch --help`) for the full reference.

---

## Configuration

Optional: only the downloaders and the optimiser read these. Copy `.env.example` to `.env` and adjust:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `NUM_TILES` | `300000` | How many photos the legacy `src.fast_downloader` fetches; not a limit for the indexer or the engine |
| `DOWNLOAD_SIZE` | `512` | Resolution at which the legacy `src.downloader` fetches photos. Existing 250 px libraries: recover per-tile with `python -m src.tools.upgrade_tiles` (COCO) into the `data/tiles_hires` overlay |
| `OPTIMIZER_SHORT_SIDE` | `512` | Max short side the optimiser downscales to, **in-place/destructive** (was 250, which softened the library) |
| `OPENVERSE_CLIENT_ID` / `_SECRET` | empty | Optional Openverse API credentials for `downloader_v2` |

---

## Print Size Guide

Maximum recommended print dimensions per resolution, at two common DPI settings (Smart engine pixel dimensions).

| Resolution | Pixels | @ 300 DPI (photo quality) | @ 150 DPI (large format) | Best for |
|---|---|---|---|---|
| **16K** | 15360 × 8640 | 130 × 73 cm | 260 × 146 cm | Billboard, large canvas, A0+ poster |
| **8K** | 7680 × 4320 | 65 × 37 cm | 130 × 73 cm | A1 poster, medium canvas |
| **4K** | 3840 × 2160 | 33 × 18 cm | 65 × 37 cm | A3 framed print |
| **2K** | 1920 × 1080 | 16 × 9 cm | 33 × 18 cm | A5 insert, digital display |

> Portrait orientations swap width and height. Sizes assume a 16:9 image; other proportions keep the long side in the Smart engine. The Symbol engine renders 4,500 / 9,000 / 16,000 px wide at 4K / 8K / 16K.

---

## Use Cases

Neural-Mosaic is built for projects that need both photographic detail *and* physical-print scale.

### Personalised Keepsake Prints — weddings, anniversaries, "first year"

Turn a portrait into a 16K mosaic assembled from 2,000–5,000 of someone's **own** photos — phone archives, social exports, family albums. Printed at 100×150 cm on canvas, the portrait reads across the room while every tile up close is a real memory.

> **Why it works:** the anti-repetition engine keeps single photographs from dominating, and the `kites` shape gives the print a gallery-ready, non-rectangular geometry.

### Brand & Campaign Visuals — hero images from product or UGC libraries

Build a campaign hero — logo, ambassador portrait, key symbol — from a product catalogue or user-generated content. Export at 16K for billboards and report covers; downscale the same render to 4K for reels and web. One render → every channel.

> **Why it works:** `Tile Tint (0–40%)` nudges tiles toward the brand palette without erasing each source image; `Color Blend (0–40%)` produces a softer variant for background layers.

### Typography Wall Art — schools, bookstores, cafés, museums

Compose literary or educational posters with the Symbol Mosaic engine: an author's portrait built from glyphs — Hanzi forming Murakami, the letters of a sonnet forming Shakespeare, or hieroglyphs forming a pharaoh. `black_on_white` reads as classic editorial; `white_on_black` suits dark modern interiors.

> **Why it works:** zero library cost (fonts replace thousands of photos), seven font families from CJK to ancient scripts, and 16K output that holds up at A0 and beyond.

---

## Requirements

- Windows 11, 64-bit (Windows 10 should work, but is untested)
- Only when run from source: Python 3.10, 3.11 or 3.12; the pinned versions of NumPy and Pillow have no builds for 3.13 and newer
- Memory: 8 GB, or 16 GB for 16K from a very large library. Measured peak at 8K: 0.7 GB with 5,000 photos, 2.7 GB with 422,000; at 16K 2 GB and up to about 4 GB
- Disk: 0.4 GB for the installed program (from source about 0.7 GB with the history and 0.3 GB for the Python packages), 0.75 or 3 GB for a photo pack; one 16K mosaic takes about 100 MB
- No graphics card
- From source also: `customtkinter`, `Pillow`, `numpy`, `scipy`, `scikit-image`, `scikit-learn`, `opencv-python-headless`, `matplotlib`, `fonttools`, `imagehash`, `requests`, `aiohttp`, `python-dotenv`, `tqdm`
- PyTorch (optional — only for the dormant depth module)

Full list: `requirements.txt`.

---

## Troubleshooting

**Q: `downloader_v2` returns 429 Too Many Requests**
A: Wait ~1 hour. The `starter` tier works without a key; for `public` / `extended` register an Openverse key (see `.env.example`). The photo packs need no key and have no such limit.

**Q: 16K render fails or crashes**
A: Close other applications and ensure several GB of free RAM (a 16K non-convex render peaks around ~4 GB). As an alternative, render at 8K.

**Q: WARNING about an incompatible index**
A: Click **"Update / Create Index"** in the GUI to rebuild `smart_index.pkl` with the current feature schema (e.g. after upgrading from an older index version). Toggling `--edge-aware` does **not** require a rebuild — the index is always 79-dim.

**Q: Symbol Mosaic shows empty boxes, or a group looks empty**
A: Rebuild the font index after adding fonts or changing groups: **"Update / Create Font Index"** or `python -m src.indexer_typo` (add `--full-scan` for the complete CJK + Hangul blocks).

**Q: Preview pane says "Select image and load index"**
A: Load both an input image and the index (sidebar for Smart, "Load Typo Index" for Symbol), then click **Generate Preview**.

---

## Known Limitations

- 16K rendering holds the full canvas in memory; a 16K non-convex render (kite/spectre) peaks around ~4 GB RAM (square/hexagon are lighter). Output is not chunked yet.
- The Polish, German and Spanish interfaces cover the program itself; technical messages from the engines in the console stay in English.
- The GUI is Windows-focused. CustomTkinter runs on Linux/macOS, but font handling and file-path assumptions target Windows.
- Tile Tint uses pixel-wise lerp in RGB space.
- The hosted Deep Zoom viewer carries three full 16K mosaics (photo · symbol · spectre) plus two 8K shapes; full pyramids total ~165 MB, well within the GitHub Pages budget.
- The `downloader_v2` CC0/PD filter trusts source metadata — rare false positives on user-uploaded content are reported upstream.
- The repository is large (~200 MB of hosted 16K Deep Zoom tiles for the live gallery + ≈120 MB bundled font library + git history); a clone with `--depth 1` downloads about 350 MB, a full one more. The tiles and fonts are committed for zero-friction setup (live gallery + Symbol Mosaic), so the initial clone takes a few minutes on a typical connection.
