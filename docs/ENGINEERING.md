# Under the hood

**English** · [Polski](ENGINEERING.pl.md)

How the engines work, what was hard, and what it costs in time and memory. Module graph: [ARCHITECTURE.md](ARCHITECTURE.md).

- [Tech Highlights](#tech-highlights)
- [How It Works](#how-it-works)
- [Architecture](#architecture)
- [Performance](#performance)
- [Project Structure](#project-structure)
- [Development History](#development-history)

---

## Tech Highlights

A few parts of this project were genuinely non-trivial to build:

- **Exact aperiodic spectre tiling.** The `spectre` shape cannot sit on any regular grid, so the engine computes the tiling with the authors' nine-metatile substitution system (Γ Δ Θ Λ Ξ Π Σ Φ Ψ, including the Γ "mystic" pair), ported to Python from [Craig S. Kaplan's reference code](https://cs.uwaterloo.ca/~csk/spectre/). This is the straight-edged version of the tile, which is aperiodic as long as mirror images are not used; tests check that every tile has the same handedness and that the frame is fully covered. See `src/spectre_tiling.py`.
- **Non-convex tile masking.** Kite and spectre tiles are non-rectangular; the engine renders each photo into a polygon mask and mean-fills the outside so neighbouring content never leaks across tile borders.
- **Density-matched typography across more than 50 Unicode blocks.** The typo indexer renders every supported glyph, measures its ink density, and skips undefined codepoints via the font's `cmap` so no ".notdef" tofu boxes scatter through the output — making even hieroglyph- and cuneiform-only mosaics readable.
- **Concurrency-safe preview.** A generation-token scheme plus a double-checked lock on the neighbour-adjacency cache keep background preview renders race-free.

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

Full module dependency graph: [docs/ARCHITECTURE.md](ARCHITECTURE.md).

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
> **Memory:** peak RAM scales with output resolution. An 8K render peaks at 0.7 GB with 5,000 photos and 2.7 GB with 422,000; a 16K render holds the full canvas in memory and peaks at roughly ~4 GB (non-convex shapes are the heaviest). Earlier builds peaked near ~10 GB at 16K; the float32 matching path and lazy tile masks roughly halved that.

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
│   ├── app_paths.py        # Folder with the user's data (source, installed, portable)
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

## Development History

Neural-Mosaic went through several approaches before settling on the current architecture:

- **v1–v2:** Semantic matching with OpenAI CLIP (ViT-B/32) — perceptually aware but colour-inaccurate.
- **v3–v4:** Hybrid CLIP + RGB scoring with VGG-19 structural analysis and tile transforms (mirror, rotations).
- **v5 (current):** Replaced learned embeddings with direct LAB colour matching. This removed the GPU-memory bottleneck of large neural models while producing sharper colour fidelity; the 5×5 LAB grid preserves the spatial-structure awareness that motivated the VGG approach.

Each iteration kept the anti-repetition logic and the multi-shape tile geometry — the most distinctive parts of the engine.
