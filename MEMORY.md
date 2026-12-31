# MEMORY.md — Neural-Mosaic

> Czytany przy każdym `/start`, więc krótki: do 10 KB. Szczegóły są w `memory/`.
> Historia sprintów zamkniętych do 2026-07-27: `MEMORY.archive.md` (tylko wyszukiwanie po haśle).

## Obowiązujące decyzje

**Dopasowanie zdjęć** → [silnik-smart](memory/silnik-smart.md)
- Cechy 5×5 LAB (75-dim) ze środkowego kwadratu zdjęcia (schemat `5x5_edge_aspects`: 7 siatek wg proporcji kafla, `_feature_banks`) + porównanie z całą biblioteką (`_euclid_f32`, float32; `cKDTree` służy tylko do mapy sąsiadów); starszy indeks działa z komunikatem (gorszy dobór), blokuje tylko zły wymiar cech.
- Rejestr kształtów: jedyne źródło prawdy to `SHAPE_MODES` (49, alfabetycznie); czytaj przez `shape_names()`, nie kopiuj listy.
- Maski: ważony re-scoring top-K, NIE sqrt(w) przed GEMM. Ścieżka GEMM („prawdziwy euklides”, inwariant A1) nietykalna.
- `NO_REPEAT_RADIUS` = 3,5; biblioteki < 5000 zdjęć zostają przy 1,5, bo mała biblioteka psuje dobór koloru.
- Kara za powtórzenia ma budżet `freq_tolerance_de` = 2,0 ΔE: pasmo bezwzględne, nasycenie miękkie. Nie wracać do względnego ani `min()`.
- Szumu nie leczyć przez blend/tint. Jakość mierzyć z `grout_preset=None`. `freq_penalty` nigdy nie kalibrować na 2K.
- Bez ramek płótno startuje od zdjęcia; w trybie Gap zostaje czerń.

**Ostrość kafli** → [hires](memory/hires.md)
- `data/tiles_hires/` to nakładka tylko przy wklejaniu; NIGDY w `LIBRARY_DIRS`. Picsum nieodzyskiwalny (dryf seedów).

**Fuga i podgląd** → [fuga](memory/fuga.md)
- `solid` musi zostać bit w bit klasyczny. Wzory rysuje się na całych krawędziach (`_join_edges`), nie per segment. Kolejność segmentów w `draw_grout` zmienia piksele.
- Poziom 1 = jednolita grubość wszystkich szwów; thin/medium/thick = 1/3/5 px.
- Podgląd ramek: fuga nakładana przez `overlay_grout` na dopasowanie bez fugi.

**Symbol Mosaic** → [typo](memory/typo.md)
- Łacinka odfiltrowana z grup egzotycznych (wyjątek: `Yarndings*`). Fonty są na dysku, nic nie pobierać; po zmianie `python -m src.indexer_typo`.
- [2026-12-30] `norm_density` = jak JASNY jest znak (0 = pełny blok). Do tej daty oba tryby dawały negatyw; pilnuje `test_dark_stays_dark`.

**Kształty** → [ksztalty](memory/ksztalty.md), [ksztalty-testy](memory/ksztalty-testy.md)
- Kształt zasługuje na miejsce, jeśli różni się w MOZAICE, nie na diagramie.
- Przed zmianą geometrii: `grep` nazwy w `engine_smart.py`, bo mogą istnieć osobne kopie ścieżki. Golden bez zmian może znaczyć, że zmieniono nieużywany kod.
- Po zmianie rejestru: `python -m src.tools.regen_goldens --check`, liczniki w 4 README, `assets/readme/shapes.png` i `docs/index.html`.
- Stałe ze schematu wyprowadzać z warunku, nie przepisywać: schemat ≠ silnik.

**Strona i README** → [seo](memory/seo.md)
- [2026-12-30] README w 4 językach (EN, PL, DE, ES): ten sam układ, obrazy bez napisów z `src/tools/make_readme_images.py`, tylko ze zdjęć publicznych i bez EXIF; szczegóły w `docs/GUIDE*.md` i `docs/ENGINEERING*.md`.
- [2026-12-30] Spectre jest znakiem programu (user): jedna sekcja „Why the spectre?” w README, bez przesady. Nasz kafel ma proste krawędzie: aperiodyczny bez odbić, więc nie pisać „strictly chiral”, „never repeats” ani „from scratch” (port kodu Kaplana).
- `docs/` jest publiczne (GitHub Pages): nie trzymać tam notatek. `docs/robots.txt` jest ignorowany.

**Ścieżki** (`src/app_paths.py`)
- [2026-12-31] Okno programu woła `enter_user_dir()` przed innymi importami: po instalacji przechodzi do folderu użytkownika (`%LOCALAPPDATA%/Neural-Mosaic`, `~/.local/share/neural-mosaic`, `portable.txt` = obok programu, `NEURAL_MOSAIC_HOME` = próby). Z kodu bez zmian. Dane pisać ścieżką względną `data/...` (indeks przetrwa przeniesienie), pliki programu czytać z `RESOURCES`. Nie uruchamiać `sys.executable -m ...`: po instalacji to drugie okno programu.

## Aktywne TODO (długoterminowe)
- [2026-12-30] **Pakiety zdjęć WDROŻONE**: 5 i 20 tys. z COCO (`src/photo_packs.py`, listy w `assets/packs/`, cel `data/library_packs/`), domyślnie z licencjami niekomercyjnymi i ostrzeżeniem, przełącznik „tylko wolne”; każde pobieranie przez `new_session()` z `src/net.py`; dobór k-means, nie farthest-point; 1 wycinek na 5 zdjęć i 2 zastępców na wiersz; pakiet 40 tys. zbędny (zysk dają wycinki) → [biblioteka-zdjec](memory/biblioteka-zdjec.md)
- [2026-12-30] **Języki GUI**: angielskie teksty w kodzie są kluczami, tłumaczenia w `assets/lang/<kod>.json` (`src/i18n.py`). Zmienny tekst wyświetlać przez `self._say(etykieta, tekst, pole=...)`, wartości z menu czytać przez `to_english(...)`; kompletność pilnuje `tests/test_i18n.py`. Nie używać `CTkTabview.set()` tuż po zmianie nazw: po 100 ms chowa inne zakładki.
- [2026-12-28] **AKTYWNY PLAN: `PLAN_POPRAWKI.md`** (sprinty S0-S9, zaakceptowany) — GUI, style ramek, ciemne kafle brzegowe, grupy penrose, audyt, galeria. Zostały posty z S7, S8 (instalator dla Windows 11; zastępcy i ścieżki gotowe, zostały paczka i kopia pakietu na GitHubie), S8b (AppImage dla Linuksa) i S9 (druga lista: Open Images). Po S7 przypomnieć userowi o Google Search Console; backlinki po S8 (`PLAN_SEO.md`).
- Odłożone „na później, w razie czego”: gładkie zdjęcia nieba i ponowna kalibracja `freq_tolerance_de` → [biblioteka-zdjec](memory/biblioteka-zdjec.md)
- Niezatwierdzone: ② kształt widoczny tylko przy 100%, ③ ziarno różne między kształtami, ④ `sierpinski` z komórką 16× mediany → [ksztalty-analiza-8k](memory/ksztalty-analiza-8k.md)
- `feature/semantic-clip`: branch jest, implementacji brak → [biblioteka-zdjec](memory/biblioteka-zdjec.md)

## Odrzucone podejścia
Nie proponować ponownie; powody → [odrzucone](memory/odrzucone.md)
- Kształty usunięte przez usera: `rhombs_funnel`, `rhombs_nopole`, `rhombs_star`, `sierpinski_carpet`, `sierpinski_d`, `sunburst`, `sunflower_disc`, `sunflower_grande_xl`, `sunflower_grande_soft`, `bloom`; propozycje `sunflower_classic`, `sunflower_corner`, `sunflower_field`.
- Fraktale: `droste_infinite_zoom`, `julia_field_mod`, `fractal_dimension_match`.
- `_CurvedMask`: zbędny, wystarcza polygonizacja łuku + `aa=4`.
- Grubość fugi zależna od obwodu kafla: wycofane → [ksztalty-analiza-8k](memory/ksztalty-analiza-8k.md)
- Archiwa food/places/dogs/flowers dla hi-res: zły stosunek zysku do pobrań; ESRGAN odroczony → [hires](memory/hires.md)
- Refaktory odłożone (nieweryfikowalne headless): handlery podglądu w `gui.py`, unifikacja 4 downloaderów, `res_map`, `range()` w `indexer_typo`, `CACHE_PATH`.

## Indeks tematów
Przeczytaj plik, zanim zmienisz coś z jego obszaru.
- [silnik-smart](memory/silnik-smart.md) — dopasowanie, LAB, GEMM, maski, promień i kara za powtórzenia, szum w niebie, ciemne brzegi, `hexagon_romb`, `brick_wall`
- [hires](memory/hires.md) — ostrość kafli, `upgrade_tiles`, `optimizer.py`, dryf picsum, bramka LAB
- [fuga](memory/fuga.md) — `grout.py`, style, kolory, poziomy, `penrose`, `sinusoid`, `calligraphy`, `koch_snowflake` w 16K, podgląd ramek, grupy i supergrupy (`shape_groups.py`), palety, motywy okna
- [typo](memory/typo.md) — `engine_typo.py`, grupy fontów, tryby kolorów, podgląd znaków
- [ksztalty](memory/ksztalty.md) — puzzle, `dragon`, `koch_*`, `gereh`, `rosette*`, `scales`, `nautilus`, `sierpinski`, audyt 49, usuwanie i zmiana nazw
- [ksztalty-testy](memory/ksztalty-testy.md) — partycja, pokrycie, dziury, T-junctions, scanline Pillow, goldeny, audyt AST, kopie ścieżek (`kites`)
- [ksztalty-analiza-8k](memory/ksztalty-analiza-8k.md) — pomiary 50 mozaik, ziarno, wierność, propozycje ①–⑦
- [biblioteka-zdjec](memory/biblioteka-zdjec.md) — Starter/Medium/Extended, COCO, licencje, dosypanie, CLIP
- [seo](memory/seo.md) — GitHub Pages, Search Console, backlinki
- [odrzucone](memory/odrzucone.md) — szczegóły i powody odrzuceń, pułapki usuwania kształtu

## Słownik projektu
- **kite** — pojedynczy latawiec (1/6 spłaszczonego heksagonu): [środek, środek_kraw(k-1), wierzchołek(k), środek_kraw(k)]
- **kites** (tryb) — deltoidalne kafelkowanie per-tile: 6 latawców/heksagon, każdy osobnym sektorem (zastąpiło stary `kite`/hat)
- **density** — średnia jasność glifu typograficznego (0=pełny blok, 1=kropka; małe = ciemne)
- **freq_penalty** — kara za ponowne użycie tego samego kafelka (domyślnie 30.0)
