# Architecture

Neural-Mosaic is a desktop application that reconstructs photographs as high-resolution mosaics (up to 16K) assembled from thousands of real images or typographic glyphs. It consists of two independent rendering engines, a shared tile indexing layer, and several photo sources — all exposed through a single CustomTkinter GUI.

## Module Dependency Graph

```mermaid
graph TD
    GUI["gui.py — CustomTkinter entry point"]
    SmartEng["engine_smart.py — SmartEngine\n(LAB matrix matching, 47 tilings)"]
    TypoEng["engine_typo.py — TypoEngine\n(ink-density glyph matching)"]
    SmartIdx["indexer_smart.py — SmartIndexer\n(5×5 LAB grids → smart_index.pkl)"]
    TypoIdx["indexer_typo.py — GlyphIndexer\n(font scan → typo_index.pkl)"]
    Downloader["downloader_v2.py — PoliteDownloader\n(Openverse + Met + NASA + …)"]
    Packs["photo_packs.py — PackDownloader\n(COCO photo packs)"]
    I18n["i18n.py — interface languages\n(assets/lang/*.json)"]
    Config["config.py — Settings\n(@dataclass, reads .env)"]
    FontGroups["font_groups.py — font group definitions"]
    AICore["ai_core.py — MiDaS DPT_Hybrid\n(legacy, lazy-loaded)"]
    Tools["src/tools/\nmake_dzi · make_zoom_gif\nmake_showcase · sanity_check · curate_starter"]

    GUI --> SmartEng
    GUI --> TypoEng
    GUI --> SmartIdx
    GUI --> TypoIdx
    GUI --> Downloader
    GUI --> Packs
    GUI --> I18n

    SmartEng --> SmartIdx

    TypoEng --> TypoIdx
    TypoEng --> FontGroups

    TypoIdx --> FontGroups

    Tools --> SmartIdx
    Tools --> SmartEng
```

## Key Modules

| Module | Role |
|---|---|
| `gui.py` | Entry point. Three tabs: *Smart Photo Mosaic*, *Symbol Mosaic (Typo)* and *Tile Library*. Spawns render threads, displays live log, manages index lifecycle. |
| `engine_smart.py` | Colour-matched photo mosaic engine. Loads `smart_index.pkl`, compares every tile sector with the whole library (float32 matrix product, `_euclid_f32`), applies anti-repetition constraints, Color Blend, and Tile Tint. |
| `engine_typo.py` | Glyph mosaic engine. Maps each cell's mean brightness to the closest glyph by ink density; renders in `black_on_white` or `white_on_black` mode. |
| `indexer_smart.py` | Encodes tile library as 5×5 LAB grids for seven tile proportions, plus four edge features (79 dimensions per proportion), and serialises to `data/smart_index.pkl`. |
| `indexer_typo.py` | Pre-renders every glyph from every font in `assets/fonts/` and stores its normalised ink density in `data/typo_index.pkl`. |
| `photo_io.py` | Opens photos the right way up (EXIF) and adds the user's own to the library as smaller copies. |
| `photo_packs.py` | Downloads ready-made packs of COCO photos and records their licences. |
| `i18n.py` | Interface languages: English texts in the code are the keys, one JSON table per other language. |
| `downloader_v2.py` | Multi-source downloader with per-source polite delays, perceptual-hash deduplication, blur/uniform-colour quality filter, and resume support. |
| `config.py` | `@dataclass` singleton `settings`; reads `.env` via `python-dotenv`. Read by the legacy downloader and `ai_core.py`, not by the mosaic engines. |
| `font_groups.py` | Defines 7 thematic font groups (CJK, Ancient, Symbols, Latin, Decorative, Handwriting, Other) used by both the indexer and the GUI dropdown. |
| `ai_core.py` | Lazy-loaded MiDaS DPT_Hybrid singleton for depth estimation (legacy — retained for future depth-aware tile placement). |
| `src/tools/` | Standalone scripts: DZI pyramid builder, zoom GIF generator, showcase crop helper, sanity checker, starter library curator. |

## Data Flow

```
1. Download      photo_packs.py, downloader_v2.py  →  data/library_*/tiles/  (JPEG images)
2. Index         indexer_smart.py  →  data/smart_index.pkl   (LAB grids + edge features)
                 indexer_typo.py   →  data/typo_index.pkl    (glyph densities)
3. Render        engine_smart.py   →  output/<name>_Smart_<ts>.jpg
                 engine_typo.py    →  output/<name>_Symbol_<ts>.png
4. Deep Zoom     make_dzi.py       →  docs/tiles/<name>.dzi + tile pyramid
                 make_all_tiles.py →  batch runner for multiple mosaics
5. Viewer        docs/viewer.html  →  GitHub Pages (OpenSeadragon)
```

## Design Decisions

- **LAB colour space over RGB** — perceptual uniformity means Euclidean distance in LAB correlates with perceived colour similarity, giving better matches than raw RGB.
- **5×5 regional grid** — captures spatial colour gradients within each tile (not just mean colour), preserving local structure without the GPU overhead of learned embeddings.
- **Exhaustive matching as a matrix product** — in 75 dimensions a tree search has little to prune, so every sector is compared with every tile through float32 BLAS; no GPU required. `cKDTree` only answers the 2-D question which tiles are neighbours.
- **Anti-repetition** — hard neighbour constraint (the same source image is not reused within about 3.5 tiles) combined with a bounded frequency penalty keeps single photographs from dominating the output.
- **No CLIP/VGG** — early versions used CLIP ViT-B/32 and VGG-19; replaced in v5 with direct LAB matching. Colour fidelity improved and VRAM requirement dropped to near zero.
