<p align="center">
  <img src="assets/icon/logo.png" width="140" alt="Neural-Mosaic logo: a spectre tile built of small coloured spectres" />
</p>

# Neural-Mosaic

**English** · [Polski](README.pl.md)

> Turn any photograph into a high-resolution mosaic — assembled from thousands of real images or typographic glyphs. Desktop app, renders up to 16K, in English and Polish.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python&logoColor=white&color=3776AB)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![GUI](https://img.shields.io/badge/GUI-CustomTkinter-1a1a2e?style=flat-square)
![Resolution](https://img.shields.io/badge/Output-up%20to%2016K-orange?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows)
![Last Commit](https://img.shields.io/github/last-commit/Piotr1686/Neural-Mosaic?style=flat-square)
![Repo Size](https://img.shields.io/github/repo-size/Piotr1686/Neural-Mosaic?style=flat-square)
![CI](https://github.com/Piotr1686/Neural-Mosaic/actions/workflows/ci.yml/badge.svg)

<p align="center">
  <img src="assets/examples/spectre_hero_magnifier.jpg" width="80%" alt="Neural-Mosaic — spectre mosaic of a parrot with a 4×4-tile zoom inset showing that every tile is a separate photograph" />
</p>
<p align="center">
  <em>A single photograph, rebuilt from thousands of others — here on the chiral aperiodic <strong>spectre</strong> monotile with black grout.</em>
</p>

<p align="center">
  <a href="https://piotr1686.github.io/Neural-Mosaic/viewer.html"><strong>🔍 Open the live zoomable gallery →</strong></a><br/>
  <sub>zoom from the whole portrait down to a single tile · real 16K mosaics · right in your browser</sub>
</p>

---

## Table of Contents

- [Live Demo](#live-demo)
- [Gallery](#gallery)
- [Quick Start](#quick-start)
- [Features](#features)
- [Tech Highlights](#tech-highlights)
- [Use Cases](#use-cases)
- [How It Works](#how-it-works)
- [Architecture](#architecture)
- [Building the Tile Library](#building-the-tile-library)
- [Configuration](#configuration)
- [Workflow Inside the GUI](#workflow-inside-the-gui)
- [CLI Usage](#cli-usage)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Performance](#performance)
- [Print Size Guide](#print-size-guide)
- [Development History](#development-history)
- [Roadmap](#roadmap)
- [Known Limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Acknowledgements](#acknowledgements)
- [Author](#author)
- [License](#license)

---

## Live Demo

**[Open the Interactive Viewer](https://piotr1686.github.io/Neural-Mosaic/viewer.html)** — zoom into real 16K mosaics right in your browser (OpenSeadragon · keyboard: `1`–`5` switch · `H` reset · `F` fullscreen). Three 16K showcases (photo · symbol · spectre) plus two 8K shapes.

---

## Gallery

### Smart Photo Mosaic — many tile geometries

<p align="center">
  <img src="assets/examples/source_portrait.jpg" width="30%" alt="Source" />
  <img src="assets/examples/mosaic_portrait_square.jpg" width="30%" alt="Square tiles" />
  <img src="assets/examples/mosaic_portrait_triangle.jpg" width="30%" alt="Triangle tiling" />
</p>
<p align="center"><em>Left: a source photo · Center and right: other photos in square and triangle tiles</em></p>

<p align="center">
  <img src="assets/examples/mosaic_portrait_hexagon.jpg" width="44%" alt="Hexagon tiling" />
  <img src="assets/examples/mosaic_portrait_kite.jpg" width="44%" alt="Kite tiling" />
</p>
<p align="center"><em>Left: <code>hexagon</code>, the parrot from above · Right: <code>kites</code>, six kites in every hexagon</em></p>

<details>
<summary>🔍 Tile detail — click to expand</summary>
<p align="center">
  <img src="assets/examples/detail_square.jpg" width="30%" />
  <img src="assets/examples/detail_triangle.jpg" width="30%" />
  <img src="assets/examples/detail_hexagon.jpg" width="30%" />
</p>
<p align="center">
  <img src="assets/examples/detail_kite.jpg" width="30%" />
  <img src="assets/examples/detail_spectre.jpg" width="30%" />
</p>
</details>

### Why the spectre?

Most photomosaics sit on a square grid, and the eye picks out its rows and columns. The **spectre**, a 14-sided tile [published in 2023](https://arxiv.org/abs/2305.17743), fills the plane without ever settling into a regularly repeating pattern, so the grid does not compete with the picture. That is why it became the emblem of this project: the logo is a spectre built of smaller spectres.

Black grout makes the geometry legible: step in and every tile resolves into a separate photograph. The spectre is one of [49 tilings](#tile-shapes) you can choose from.

> 📖 **Read the write-up:** [Photomosaics on an aperiodic monotile](docs/posts/aperiodic-monotile-mosaic.md) — what the spectre is, why it suits a mosaic, and how the engine tiles it.

<table>
  <tr>
    <td align="center"><b>Full mosaic</b><br><img src="assets/examples/spectre_full.jpg" width="320" alt="Spectre full"></td>
    <td align="center"><b>Zoom ×2.5</b><br><img src="assets/examples/spectre_zoom1.jpg" width="320" alt="Spectre mid zoom"></td>
    <td align="center"><b>Zoom — single tiles</b><br><img src="assets/examples/spectre_zoom2.jpg" width="320" alt="Spectre extreme zoom"></td>
  </tr>
</table>
<p align="center"><em>16K render · spectre monotile · black grout · 15% tile tint.</em></p>

### Output resolution comparison — same source, same tile shape

<table>
  <tr>
    <td align="center"><b>2K</b> — 1920 × 1080 px<br><img src="assets/examples/res_2K.jpg" width="420" alt="2K mosaic"></td>
    <td align="center"><b>4K</b> — 3840 × 2160 px<br><img src="assets/examples/res_4K.jpg" width="420" alt="4K mosaic"></td>
  </tr>
  <tr>
    <td align="center"><b>8K</b> — 7680 × 4320 px<br><img src="assets/examples/res_8K.jpg" width="420" alt="8K mosaic"></td>
    <td align="center"><b>16K</b> — 15360 × 8640 px<br><img src="assets/examples/res_16K.jpg" width="420" alt="16K mosaic"></td>
  </tr>
</table>
<p align="center"><em>Tile size 75 px — higher resolution means more tiles and finer detail. Square (mirrored) shape, blend 20%, tint 20%.</em></p>

### Symbol Mosaic — the same photo, seven font groups

The typographic engine rebuilds an image from glyphs whose **ink density** matches the local brightness. Every font group produces a distinct aesthetic — from CJK and clean monospace to **Egyptian hieroglyphs**, mathematical symbols and emoji.

<p align="center">
  <img src="assets/examples/typo_matrix_groups.jpg" width="92%" alt="Symbol mosaic — font group comparison" />
</p>
<p align="center"><em>Same source, six of the seven font groups · 16K · black-on-white. (The seventh group, <em>Other / uncategorized</em>, is omitted here.)</em></p>

<p align="center">
  <img src="assets/examples/typo_glyph_detail.jpg" width="92%" alt="Glyph close-up: CJK, hieroglyphs/cuneiform, handwriting" />
</p>
<p align="center"><em>Same region up close — CJK, ancient scripts and handwriting. Every glyph is fully formed (no ".notdef" tofu boxes), even cuneiform and hieroglyphs.</em></p>

### Symbol Mosaic — font size vs. legibility

<p align="center">
  <img src="assets/examples/typo_matrix_size.jpg" width="92%" alt="Symbol mosaic — font size comparison" />
</p>
<p align="center"><em>Smaller glyphs pack denser detail; larger glyphs stay individually readable. 16K · black-on-white.</em></p>

<p align="center">
  <img src="assets/examples/symbol_zoom.gif" width="70%" alt="Symbol mosaic zoom-in" />
</p>
<p align="center"><em>Glyphs resolve into recognisable characters as you zoom in — 16K output, black-on-white mode.</em></p>

### Symbol Mosaic — two style modes

The same render in both style modes. `black_on_white` reads as classic editorial; `white_on_black` suits dark modern interiors. Toggle it from the GUI or with `--mode` on the CLI.

<p align="center">
  <img src="assets/examples/typo_mode_compare.jpg" width="92%" alt="Symbol mosaic — black-on-white vs white-on-black" />
</p>
<p align="center"><em>Identical photo and font group (Latin monospace) — only the style mode differs. 8K.</em></p>

### GUI Demo

<p align="center">
  <img src="assets/demo.gif" width="80%" alt="Neural-Mosaic GUI demo" />
</p>

---

## Quick Start

```bash
git clone https://github.com/Piotr1686/Neural-Mosaic.git
cd Neural-Mosaic
pip install -r requirements.txt
python -m src.gui
```

Then, in the program: click **Photo Pack: 5,000**, wait for the index, select an image and render. The interface is in **English and Polish** (*Appearance & Language…*).

> **GPU note:** the mosaic engines run entirely on **CPU** — no GPU is required. PyTorch is only used by an optional, currently-dormant depth module; install the matching [PyTorch build](https://pytorch.org/get-started/locally/) only if you plan to experiment with it.
>
> **Fonts for the Symbol Mosaic are bundled** in `assets/fonts/` — nothing to download. To add your own, drop `.ttf` / `.otf` files there and re-scan from the GUI.

---

## Features

Neural-Mosaic is a standalone desktop tool with two independent creative engines, both reachable from a single dark-themed GUI plus a headless CLI. Load an image, configure a handful of options, and click **Render** — the work runs in a background thread while the interface stays responsive.

### Smart Photo Mosaic

Reconstructs the target image by tiling it with photographs from your library. Matching is done in **CIE-LAB colour space** using a 5×5 regional grid per tile (75 dimensions), which preserves both overall hue and local colour transitions. Every sector is compared with every tile in the library, as one large matrix product on the CPU, so the best match is never missed.

| Control | Options |
|---|---|
| Output resolution | 2K · 4K · 8K · **16K** |
| Tile size multiplier | 0.5 · 0.75 · 1.0 · 1.75 · 2.0 |
| Tile shape | **49 tilings** — see [the full list](#tile-shapes) below |
| Allow Mirroring | Horizontally flips tiles on the fly, doubling the effective library without using extra disk |
| Tile Borders | Off · uniform gap · grout lines (`thin` / `medium` / `thick`) in 12 stroke styles and a choice of colours |
| Outline level | Each tile · Groups · Super-groups — see [Tile groups](#tile-groups) |
| Color Blend | 0%–40% — blends the original photo over the mosaic for softer transitions |
| Tile Tint | 0%–40% — shifts each tile toward the target sector mean for tighter colour accuracy |

The **`kites`** shape splits each flat-topped hexagon into 6 kites and renders every kite as its own photo (deltoidal trihexagonal grid). The **`spectre`** shape tiles the image with the aperiodic monotile from 2023, always in one handedness — see [Tech Highlights](#tech-highlights).

#### Tile shapes

All **49 tilings** partition the frame exactly — no gaps, no overlaps — and each is pinned by pixel-exact golden tests. The single source of truth is `SHAPE_MODES` in `src/engine_smart.py`; list them at runtime with `python -c "from src.engine_smart import shape_names; print(shape_names())"`.

| Family | Shapes |
|---|---|
| **Lattices** (12) | `square` · `rectangle_3x1` · `brick_wall` · `hexagon` · `hexagon_romb` · `romb` · `triangle` · `stagger_tri` · `scales` · `braid` · `weave` · `moire` |
| **Classical tessellations** (15) | `cairo` · `floret` · `pinwheel` · `trunc_hex` · `trunc_square` · `rhombitrihex` · `pythagorean` · `kites` · `truchet` · `truchet_hex` · `voderberg` · `escher_hex` · `puzzle_classic` · `puzzle_hex` · `puzzle_ribbon` |
| **Aperiodic / quasicrystal** (6) | `spectre` · `penrose` · `penrose_p2` · `ammann_beenker` · `girih` · `gereh` |
| **Fractal** (6) | `sierpinski` · `koch_island` · `koch_snowflake` · `dragon` · `gosper` · `rosette_fractal` |
| **Radial & organic** (10) | `voronoi` · `pebbles` · `phyllotaxis` · `nautilus` · `rosette` · `poincare` · `sunflower_grande` · `sunflower_grande_inverse` · `sunflower_rings` · `sunflower_soft` |

#### Tile groups

Grout does not have to follow every tile. In **every one of the 49 shapes** the tiles can be gathered into **groups** and **super-groups**, and the grout can outline just those: flowers of seven in `hexagon`, supertiles in `spectre`, spiral arms in the sunflowers.

- **Layouts.** Each shape offers three ways of grouping its tiles; `square`, `triangle`, `hexagon`, `kites`, `poincare` and `penrose` also keep their classic one. The GUI shows them as clickable miniatures and remembers your choice for each shape.
- **Preview.** The shape scheme zooms with the tile size, so whole super-groups fit in view. **Colour groups** paints groups instead of single tiles, and five colour palettes are available.
- **Background.** *Appearance & Language…* offers five window themes with a spectre-tile pattern.

**Anti-repetition system.** A photograph is not used twice within a few tiles of itself, and a frequency penalty that grows with every reuse favours photos not used yet. Together they keep single photographs from dominating the composition (details in [How It Works](#how-it-works)).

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

## Tech Highlights

A few parts of this project were genuinely non-trivial to build:

- **Exact aperiodic spectre tiling.** The `spectre` shape cannot sit on any regular grid, so the engine computes the tiling with the authors' nine-metatile substitution system (Γ Δ Θ Λ Ξ Π Σ Φ Ψ, including the Γ "mystic" pair), ported to Python from [Craig S. Kaplan's reference code](https://cs.uwaterloo.ca/~csk/spectre/). This is the straight-edged version of the tile, which is aperiodic as long as mirror images are not used; tests check that every tile has the same handedness and that the frame is fully covered. See `src/spectre_tiling.py`.
- **Non-convex tile masking.** Kite and spectre tiles are non-rectangular; the engine renders each photo into a polygon mask and mean-fills the outside so neighbouring content never leaks across tile borders.
- **Density-matched typography across more than 50 Unicode blocks.** The typo indexer renders every supported glyph, measures its ink density, and skips undefined codepoints via the font's `cmap` so no ".notdef" tofu boxes scatter through the output — making even hieroglyph- and cuneiform-only mosaics readable.
- **Concurrency-safe preview.** A generation-token scheme plus a double-checked lock on the neighbour-adjacency cache keep background preview renders race-free.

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

## How It Works

### Smart Engine — colour matching

Every tile is a **79-dimensional feature vector**: a 5×5 grid of cells, laid over the part of the photo the tile will show (the index keeps a grid for seven tile proportions, from 1:3 to 3:1), described by their mean LAB (L\*, a\*, b\*) values (75 dims) plus four edge-luminance features. This captures the dominant colour, the spatial colour gradient and local edge structure. At render time the distances from each sector to **all** tiles are computed as a float32 matrix product, and the closest few hundred go on to the anti-repetition step; this stays practical with 400,000+ tiles. (A `cKDTree` is used too, but only to find which tiles are neighbours.) The index is **always** built at 79 dimensions; the `--edge-aware` flag only switches whether the four edge features are *used* during matching (mutually exclusive with mirroring) — it does not change how the index is built.

### Typo Engine — brightness matching

Each glyph is pre-rendered and its **normalised ink density** (fraction of dark pixels) stored. At render time the engine maps each cell's mean brightness to the closest glyph by density, picks one at random from a small window around that density for variety, and draws it in the chosen style mode.

### Anti-repetition (Smart Engine)

- **Neighbour constraint:** for every tile, the engine collects the tiles already placed within a radius of ~3.5× the tile size (1.5× for libraries under 5,000 photos, which would run out of good colour matches) and adds a very large penalty (effectively forbidding) to reusing the same *source file* among them.
- **Frequency penalty:** each use of a source file increments a counter, and the score becomes `distance + penalty`, where `penalty` grows with `used_count² × freq_penalty × 0.001` (`freq_penalty = 30.0` by default) — a quadratic, self-balancing pressure toward variety.
- **Colour-fidelity band:** the penalty is bounded. Left unbounded it eventually outgrows any colour difference, and in a flat region such as sky it pushes the choice past every tile that actually matches, down to dark, badly-matching ones. Each sector therefore gets a budget of `freq_tolerance_de` CIELAB ΔE (2.0 by default) around its best available match: the penalty may reorder candidates inside that band, but can never promote one from outside it. Measured on an 8K render, this cuts dark pixels in a flat sky from 6.5% to 1.3% and halves the sky's standard deviation.
- Both rules treat all mirrored variants of an image as a single source identity.

---

## Architecture

```mermaid
flowchart LR
    DL["Photos<br/>photo packs · museums · your own"] --> LIB["Tile Library<br/>data/library_*/tiles"]
    LIB --> IDX["Indexer<br/>5x5 LAB grids + edges"]
    IDX --> SPKL[("smart_index.pkl")]
    FON["Fonts<br/>assets/fonts"] --> TIDX["Typo Indexer<br/>glyph ink density"]
    TIDX --> TPKL[("typo_index.pkl")]
    SPKL --> SE["SmartEngine<br/>LAB matrix match"]
    TPKL --> TE["TypoEngine<br/>brightness match"]
    SRC["Source image"] --> SE
    SRC --> TE
    SE --> OUT["Mosaic — up to 16K"]
    TE --> OUT
```

Full module dependency graph: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Building the Tile Library

A mosaic is only as good as its photos: a few thousand varied ones are enough to start.

**Photo packs (recommended).** Click **Photo Pack** in the sidebar, or:

```bash
python -m src.photo_packs 5000               # or 20000
python -m src.photo_packs 5000 --free-only   # only licences that allow commercial use
```

The packs are lists of photos from the public [COCO](https://cocodataset.org/) dataset, chosen to cover colours evenly; the files come from COCO's own server (about 0.75 GB for 5,000 photos, 3 GB for 20,000) into `data/library_packs/`. Photos you already have are skipped, and the GUI builds the index at the end.

> **Licences.** By default about 60% of the photos in a pack have *non-commercial* Creative Commons licences: fine for private prints, not for anything you sell or advertise with. **Free licences only** (`--free-only`) leaves them out. `data/library_packs/LICENCES.csv` lists the licence and the author's page of every photo.

**Your own photos.** Click **Import Your Photos…**, or drop them into `data/library_private/tiles/`, then click **Update / Create Index**.

**Museum & open art.** A polite downloader for CC0 and public-domain images from Openverse, the Metropolitan Museum, the Art Institute of Chicago, NASA, the Cleveland Museum of Art and Wikimedia Commons, in `starter` / `public` / `extended` sizes. The `starter` size is also a button in the GUI. An Openverse key (optional, raises rate limits) goes in `.env`.

```bash
python -m src.downloader_v2 starter
```

To shrink oversized photos and drop corrupt files (this **overwrites** the files in the library): `python -m src.optimizer`.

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

## Workflow Inside the GUI

### Smart Photo Mosaic

1. **Sidebar → "Update / Create Index"** — scans every configured tile-library directory (`data/library_*/tiles/` and the legacy `data/tiles/`, defined in `src/library_dirs.py`) and builds `data/smart_index.pkl`. Run once after adding photos; later loads take seconds.
2. **Sidebar → "Load Smart Index"** — loads the pre-built index into memory.
3. **Tab: Smart Photo Mosaic** — select the input image, choose resolution, tile shape and options. Click **Generate Preview** for a quick proof.
4. **Sidebar → "Set Output Folder"** + optionally a **Project Name**.
5. Click **RENDER SMART MOSAIC**. Progress is logged live in the sidebar console. The file is saved as `<ProjectName>_Smart_<timestamp>.jpg`.

### Symbol Mosaic (Typo)

1. **Tab: Symbol Mosaic → "Update Database (Scan Assets)"** — indexes every font in `assets/fonts/`. Run once after adding fonts.
2. **"Load Typo Index (Fast)"** — loads the font index; the status label shows how many symbols are ready.
3. Select the input image, choose resolution, symbol size, font groups and style mode. No group is ticked at start; ticking one shows random glyphs from it. Click **Generate Preview** for a proof.
4. Click **RENDER SYMBOL MOSAIC**. The file is saved as `<ProjectName>_Symbol_<timestamp>.png`.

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
# Turn a finished mosaic into a Deep Zoom pyramid for OpenSeadragon
python -m src.cli dzi output/mosaic.jpg ./my_site/tiles
```

### Common options

| Option | Engine | Default | Notes |
|---|---|---|---|
| `--engine {smart,typo}` | both | required | Which renderer to use |
| `--res {2K,4K,8K,16K}` | both | `8K` | Output resolution |
| `--index PATH` | both | `data/<engine>_index.pkl` | Override index location |
| `--shape SHAPE` | smart | `square` | Any of the [49 tilings](#tile-shapes) |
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

## Project Structure

```
Neural-Mosaic/
├── src/
│   ├── gui.py              # Entry point — CustomTkinter app (3 tabs)
│   ├── engine_smart.py     # Colour-matched photomosaic engine (LAB)
│   ├── engine_typo.py      # Typography / glyph mosaic engine
│   ├── shape_groups.py     # Tile groups and super-groups: layouts for every shape
│   ├── spectre_tiling.py   # Aperiodic spectre monotile substitution system
│   ├── preview.py          # PreviewRenderer — 300 ms debounced background render
│   ├── cli.py              # Headless CLI: render, batch and dzi subcommands
│   ├── indexer_smart.py    # Builds data/smart_index.pkl
│   ├── indexer_typo.py     # Builds data/typo_index.pkl
│   ├── font_groups.py      # Font group definitions for the typo engine
│   ├── library_dirs.py     # Single source of truth for tile library paths
│   ├── i18n.py             # Interface languages (tables in assets/lang/)
│   ├── photo_packs.py      # Ready-made photo packs from COCO
│   ├── downloader_v2.py    # Polite CC0/PD downloader (museums, NASA, Openverse, Wikimedia)
│   ├── optimizer.py        # Image normalisation & cleanup
│   ├── ai_core.py          # MiDaS depth model (retained for future depth-aware features)
│   └── config.py           # Settings dataclass (reads .env)
├── assets/
│   ├── fonts/              # Bundled .ttf / .otf fonts (+ licenses/)
│   ├── lang/               # Interface translations, one JSON per language
│   ├── packs/              # Lists of photos in the photo packs
│   └── examples/           # Gallery images
├── data/
│   ├── library_*/tiles/    # Tile libraries: packs, starter, public, public_2, extended, private (see src/library_dirs.py)
│   ├── tiles/              # Legacy downloader target
│   └── .thumbs/            # Thumbnail cache (runtime, not in repo)
├── tests/
├── .env.example
├── CONTRIBUTING.md
├── Makefile
└── requirements.txt
```

---

## Requirements

- Python 3.10+
- `customtkinter`, `Pillow`, `numpy`, `scipy`, `scikit-image`, `scikit-learn`, `opencv-python-headless`, `matplotlib`, `fonttools`, `imagehash`, `requests`, `aiohttp`, `python-dotenv`, `tqdm`
- PyTorch (optional — only for the dormant depth module)

Full list: `requirements.txt`.

---

## Performance

Benchmarked on: **i5-12500H · 32 GB DDR4** (the engines run on CPU; no GPU is used). Library of about 455,000 photos, December 2026. Reproduce with `python -m tests.benchmark`.

<!-- BENCHMARK:START -->
| Operation | Time |
|---|---|
| Index 10,000 tiles | 16 s |
| Index 50,000 tiles | 1.4 min |
| Render 4K · square tiles | 8.9 s |
| Render 8K · hexagon tiles | 37 s |
| Render 16K · `kites` tiles | 4.7 min |
| Symbol mosaic 8K · black-on-white | 22 s |
<!-- BENCHMARK:END -->

> A single "Time" column is intentional — both engines run on CPU, so there is no separate GPU path. 16K with a non-convex shape (kite/spectre) is the heavy extreme; rectangular shapes and lower resolutions are far faster.
>
> **Memory:** peak RAM scales with output resolution. 4K/8K renders stay around ~1.5 GB; a 16K render holds the full canvas in memory and peaks at roughly ~4 GB (non-convex shapes are the heaviest). Earlier builds peaked near ~10 GB at 16K; the float32 matching path and lazy tile masks roughly halved that.

### Performance engineering — taking 16K from ~10 GB to ~4 GB

The 16K path originally peaked near ~10 GB of RAM and took ~21 minutes per render. Profiling brought it to **3.9 GB and 5.9 minutes — without changing a single output pixel.** (Figures from that time; the table above is current.) It's a compact case study in *measure → attribute → fix under an invariant*:

**1 · Make the peak measurable.** The benchmark sampled RSS only before and after each render, so the real spike — transient, gone in milliseconds — never showed up. A 50 ms background sampler thread (`PeakRAMSampler`, `tests/benchmark.py`) now captures the true peak of the whole run.

**2 · Attribute the spike.** It wasn't the canvas (the 16K RGBA buffer is only ~0.5 GB, and it's resident, not a spike). The culprit was tile matching: SciPy's `cdist` ran in **float64** over the entire 454,857-tile library on every chunk — a `target × library` distance matrix that, doubled for mirrored tiles, transiently allocated ~3.6 GB and dragged the total toward ~10 GB.

**3 · Replace it under a numerical invariant.** `_euclid_f32` (`src/engine_smart.py`) computes the identical Euclidean distance via the GEMM identity `‖a‖² + ‖b‖² − 2·a·b` in **float32**, with an adaptive chunk size that caps each matrix at ~256 MB. *Invariant:* it must return the **true** Euclidean distance (final `sqrt`) — the score is `distance + frequency_penalty`, an additive blend that squared distances would silently unbalance. Parity vs `cdist` is verified in tests: max error `4.6e-6`, identical top-k, identical winner per tile.

**4 · Defer allocation under a bit-exact invariant.** Non-convex shapes (kite/spectre) used to materialise a PIL mask per sector up front. `_LazyMask` stores the polygon and rasterises only at composite time. *Invariant:* the render must be **bit-for-bit identical** (kite at native `aa=1`, spectre supersampled `aa=4` + LANCZOS) — locked down by golden SHA-256 tests in CI.

| 16K · kite | Before | After |
|---|---|---|
| Peak RAM (full run) | ~10 GB | **3.9 GB** |
| Render time | ~21 min | **5.9 min** |

The speedup came for free: float32 GEMM replaced float64 `cdist`, so matching got both leaner *and* faster. The deliberate non-goal was chunked-canvas rendering — it attacks the *smallest* contributor (the canvas) while breaking the `_do_render → PIL` contract the preview and GUI depend on, so it only pays off beyond 16K.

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

## Development History

Neural-Mosaic went through several approaches before settling on the current architecture:

- **v1–v2:** Semantic matching with OpenAI CLIP (ViT-B/32) — perceptually aware but colour-inaccurate.
- **v3–v4:** Hybrid CLIP + RGB scoring with VGG-19 structural analysis and tile transforms (mirror, rotations).
- **v5 (current):** Replaced learned embeddings with direct LAB colour matching. This removed the GPU-memory bottleneck of large neural models while producing sharper colour fidelity; the 5×5 LAB grid preserves the spatial-structure awareness that motivated the VGG approach.

Each iteration kept the anti-repetition logic and the multi-shape tile geometry — the most distinctive parts of the engine.

---

## Roadmap

- [x] On-demand preview in the GUI, with instant tiling schemes and glyph samples
- [x] Tile library browser — thumbnail grid, LAB coverage map, tile selection & exclusion export
- [x] CLI mode for batch processing — see [CLI Usage](#cli-usage)
- [x] Real (non-ASCII) script support across all seven font groups — hieroglyphs, cuneiform, math, emoji, Arabic/Bengali/Sinhala
- [x] Export to deep-zoom (DZI) — `dzi` CLI subcommand + GUI "Export Deep Zoom" button, powering the [live gallery](https://piotr1686.github.io/Neural-Mosaic/viewer.html)
- [x] One-click photo packs, 5,000 and 20,000 photos, with licence information
- [x] Interface in English and Polish
- [ ] Windows installer: run it without installing Python
- [ ] Plugin system for custom tile shapes

---

## Known Limitations

- 16K rendering holds the full canvas in memory; a 16K non-convex render (kite/spectre) peaks around ~4 GB RAM (square/hexagon are lighter). Output is not chunked yet.
- The Polish interface covers the program itself; technical messages from the engines in the console stay in English.
- The GUI is Windows-focused. CustomTkinter runs on Linux/macOS, but font handling and file-path assumptions target Windows.
- Tile Tint uses pixel-wise lerp in RGB space.
- The hosted Deep Zoom viewer carries three full 16K mosaics (photo · symbol · spectre) plus two 8K shapes; full pyramids total ~165 MB, well within the GitHub Pages budget.
- The `downloader_v2` CC0/PD filter trusts source metadata — rare false positives on user-uploaded content are reported upstream.
- The repository is large (~220 MB of hosted 16K Deep Zoom tiles for the live gallery + ≈120 MB bundled font library + git history); a fresh clone downloads about 420 MB. The tiles and fonts are committed for zero-friction setup (live gallery + Symbol Mosaic), so the initial clone takes a few minutes on a typical connection.

---

## Troubleshooting

**Q: `downloader_v2` returns 429 Too Many Requests**
A: Wait ~1 hour. The `starter` tier works without a key; for `public` / `extended` register an Openverse key (see `.env.example`). The photo packs need no key and have no such limit.

**Q: 16K render fails or crashes**
A: Close other applications and ensure several GB of free RAM (a 16K non-convex render peaks around ~4 GB). As an alternative, render at 8K.

**Q: WARNING about an incompatible index**
A: Click **"Update / Create Index"** in the GUI to rebuild `smart_index.pkl` with the current feature schema (e.g. after upgrading from an older index version). Toggling `--edge-aware` does **not** require a rebuild — the index is always 79-dim.

**Q: Symbol Mosaic shows empty boxes, or a group looks empty**
A: Rebuild the font index after adding fonts or changing groups: **"Update Database (Scan Assets)"** or `python -m src.indexer_typo` (add `--full-scan` for the complete CJK + Hangul blocks).

**Q: Preview pane says "Select image and load index"**
A: Load both an input image and the index (sidebar for Smart, "Load Typo Index" for Symbol), then click **Generate Preview**.

---

## Contributing

Contributions, issues and feature requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

---

## Acknowledgements

- [COCO dataset](https://cocodataset.org/) and the Flickr photographers whose pictures fill the photo packs
- [Openverse](https://openverse.org/), [The Metropolitan Museum of Art](https://metmuseum.github.io/) & [Art Institute of Chicago](https://api.artic.edu/) — CC0 / public-domain artwork for the curated downloader
- [Google Noto Fonts](https://fonts.google.com/noto) — the bulk of the bundled glyph library
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — modern dark-themed GUI framework
- Smith, Myers, Kaplan & Goodman-Strauss — *A Chiral Aperiodic Monotile* ([arXiv:2305.17743](https://arxiv.org/abs/2305.17743)), and Craig S. Kaplan's [spectre reference code](https://cs.uwaterloo.ca/~csk/spectre/), which `src/spectre_tiling.py` is ported from

---

## Author

**Piotr Łazowski** — [github.com/Piotr1686](https://github.com/Piotr1686)

---

## License

MIT — use it, fork it, build on it. See [LICENSE](LICENSE). Bundled fonts retain their own OFL 1.1 / Apache 2.0 licenses (`assets/fonts/licenses/`).
