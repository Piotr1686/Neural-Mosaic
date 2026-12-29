# Nakładka tiles_hires i upgrade kafli

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Architektura -->
[2026-07-09] **Nakładka hi-res `tiles_hires/` — punkt 4 planu jakości WDROŻONY i ZWERYFIKOWANY A/B** (commity 9e5b6cf, 3515769, 00df732, 7d8c3f9, 6bf7ac4, 6783a46; 303 testy; PLAN_HIRES.md = plan kanoniczny)
- DIAGNOZA: winowajcą miękkich kafli był `src/optimizer.py` (TARGET_SHORT_SIDE=250, nadpis in-place) — zmiażdżył całą bibliotekę 421k kafli z pełnej rozdzielczości datasetów (COCO ~640px, Food-101 512px…); archiwa źródłowe skasowane, oryginały nie istnieją lokalnie
- ARCHITEKTURA: paste-time overlay — `engine_smart.HIRES_DIR` (`data/tiles_hires/`, kluczowana nazwą pliku); `_load_hires_overlay()` buduje set nazw RAZ na render (zero stat per kafel), `_resolve_tile_path()` podmienia ścieżkę tylko przy wklejaniu; dopasowanie/indeks/GEMM NIETKNIĘTE (inwariant A1); pusta nakładka = render bit-w-bit (goldeny bez regeneracji). INWARIANT: `tiles_hires` NIGDY w LIBRARY_DIRS (indexer by zdublował, optimizer zmiażdżył) — guard + test
- PĘTLA: `create_mosaic` zapisuje `<stem>_used_tiles.json` (kafle z count>0; preview bez I/O) → `python -m src.tools.upgrade_tiles --used-json …` (router per-źródło, async fetch, zapis bajtów as-is) → następny render automatycznie ostry
- BRAMKA LAB (`verify_identity`, 5×5 CIELAB deltaE, próg 8.0): każdy pobrany plik porównywany z oryginałem 250px; złapała DRYF PICSUM — `picsum.photos/seed/{idx}` zwraca dziś INNE zdjęcia (deltaE ~49) → picsum NIEodzyskiwalny, domyślnie niepobierany (opt-in `--include-picsum`). COCO odzyskiwalny per-file (id z nazwy: `coco_train_*`→train2017, `coco_*`→unlabeled2017; kolejność prefiksów = inwariant routera)
- EMPIRIA A/B (0013.jpg, 8K, tile_scale=3.0): upgrade 313/313 COCO → re-render; przypisania identyczne; ostrość (wariancja Laplace'a) **+48.7% globalnie**, komórki do 4×; dowód `output/0013_ab_comparison.png`. Rozkład użytych kafli z realnych renderów: COCO ~69%, archiwa ~15%, stracone ~15%
- PREWENCJA (nowi userzy): `DOWNLOAD_SIZE=512` w config (odsklejone od TILE_SIZE=75 — to było źródło miękkich świeżych pobrań), optimizer 250→512 (env `OPTIMIZER_SHORT_SIDE`) + delete-corrupt tylko za flagą + guard na tiles_hires
- DECYZJA: Sprint 5 (archiwa food/places/dogs/flowers) ZAMKNIĘTY — NIE robić (8 GB pobrań za +16% przy ~15% straconych = zły ROI); wyjątek on-demand: places-only (2.3 GB → ~10%); ESRGAN odroczony — wraca TYLKO jeśli deep-zoom DZI ujawni widoczną miękkość kafli nie-COCO
