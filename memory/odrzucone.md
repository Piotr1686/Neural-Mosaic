# Odrzucone podejścia: szczegóły

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Odrzucone podejścia -->
[2026-07-26 / 2026-08-20] **Selekcja kształtów — 10 USUNIĘTYCH CAŁKOWICIE, nie proponować ponownie** (9 przy cullu 59→50, + `bloom` 2026-08-20)
- Werdykt usera po przeglądzie 59 mozaik 8K. Wycięte z projektu (generatory, `SHAPE_MODES`, goldeny, testy, `assets/shape_schemes/`, wpisy w `src/tools/gen_*_schemes.py`): `rhombs_funnel`, `rhombs_nopole`, `rhombs_star`, `sierpinski_carpet`, `sierpinski_d`, `sunburst`, `sunflower_disc`, `sunflower_grande_xl`, `sunflower_grande_soft`. **REJESTR = 50.**
- Wybór potwierdzony obiektywnie: 3 odrzucone `rhombs_*` miały NAJGORSZĄ wierność wobec oryginału (dE 15,1 / 15,2 / 15,7 przy medianie 12,0 w całym zestawie).
- **PUŁAPKI usuwania kształtu** (promień rażenia większy niż nazwa sugeruje): `_sun_arc` mimo nazwy od `sunburst` jest współdzielony przez `scales`/`nautilus`/`voderberg`/`truchet` — usunięcie razem z sunburstem wywaliło **25 testów** w kształtach nietkniętych. Cała maszyneria log-spiralna (`_log_quads`/`_log_mesh`/`_bridge`/`_rosette`/`_emit_polys`/`_rh_*`) była wyłącznie pod `rhombs_*` → 234 linie martwego kodu do usunięcia. `_sierp4` osierocony po `sierpinski_d`. `src/tools/gen_e7_schemes.py` importuje generatory wprost → crash na imporcie, jeśli nie zaktualizowany.
- Kolejność `SHAPE_MODES` zmieniona na **ALFABETYCZNĄ**; nic od niej nie zależy (każdy konsument szuka nazwy w słowniku). Dropdown kształtów w GUI otwiera się w **2 kolumnach** (`_spread_dropdown_columns` w `gui.py`: CTk dropdown to `tkinter.Menu`, wspiera per-wpis `columnbreak`) — 50 pozycji w jednej kolumnie nie mieści się na ekranie.

<!-- dawna sekcja: Odrzucone podejścia -->
[2026-07-11] **`_CurvedMask` (osobna maszyneria masek krzywoliniowych) — ODRZUCONY, nie wracać**
- PLAN_SHAPES zakładał `_CurvedMask` jako warunek truchet ×2 („Tier B"). Zbędny: polygonizacja łuku z sub-pikselową strzałką + `aa=4` w `_LazyMask` daje ten sam wynik rastrowy, a sunburst udowodnił to w produkcji. Szczegóły w sekcji TODO, wpis [2026-07-11b].

<!-- dawna sekcja: Odrzucone podejścia -->
[2026-07-05b] **Sunflower — odrzucone przez usera** (nie proponować ponownie):
- `sunflower_classic` (Voronoi Vogela, biegun w środku, złoto) — za blisko istniejącego `bloom`; różnica tylko paletą to za mało
- `sunflower_corner` (biegun w rogu kadru) i `sunflower_field` (2-3 głowy ściśnięte Voronoiem) — odrzucone wprost; generatory usunięte (historia w gicie, commit db6cee5)
- Środki rhombs — 3 nieudane podejścia zanim zapadł werdykt „same romby": 55 klinów z bieguna (slivery 9:1), pierścienie per-krawędź pętli (sunburst — pętla ma 55 krawędzi vs ~34 quady/obwód siatki), pierścienie skalowane pętlą (dziedziczą gwiaździsty zygzak; pętla to gwiazda ±25% promienia)

<!-- dawna sekcja: Odrzucone podejścia -->
[2026-07-05] **Fraktale — 3 pomysły SKREŚLONE przez usera po procesie adwersarialnym** (nie proponować ponownie):
- `droste_infinite_zoom` (doklejane poziomy piramidy DZI poniżej natywnej rozdzielczości): make_dzi ładuje jeden raster i resizuje w dół — wymagałoby proceduralnego generatora kafli + custom TileSource w JS; oś „nieskończonego zanurzenia" przejęta przez zoom_movie
- `julia_field_mod` (pole Julii/Mandelbrota moduluje rotację/nasycenie PO doborze kafla): motyw nie przetrwa podmiany kolorów zdjęciami — czyta się jako brud renderu; wróciłby tylko jako sterowanie DOBOREM (inny pomysł)
- `fractal_dimension_match` (wymiar fraktalny box-counting jako cecha dopasowania): na kafelku 75 px fit log-log z 2-3 punktów = szum; plus reindeks ~455k kafli i trzeci duplikowany inwariant wagi obok EDGE_WEIGHT

<!-- dawna sekcja: Odrzucone podejścia -->
[2026-06-14] **Refaktory świadomie odłożone po code-review (Fala 4)** — niski zysk / wysokie ryzyko / nieweryfikowalne headless:
- Dedup ~8 handlerów preview smart/typo w `gui.py` (GUI bez testów)
- Unifikacja 4 downloaderów (downloader, downloader_v2, get_mega_pack, get_special_datasets) pod wspólny interfejs
- Centralizacja `res_map`/listy rozdzielczości (zbiór 2K/4K/8K/16K stabilny, drift teoretyczny, przeciąga przez nieotestowane GUI)
- `range()` w `indexer_typo` gubi ostatni codepoint bloków — NIE ruszać: częściowo zamierzone subsety, a CJK już poprawnie półotwarte
- Usunięcie `CACHE_PATH` z `config.py` — ma testy (test_config), nieszkodliwe
