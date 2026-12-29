# Fuga (grout) i podgląd ramek

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

[2026-12-29] **Układy grup w silniku (B, etap 1)** — `src/shape_groups.py`: `layout_titles`, `DEFAULT_LAYOUT`, `group_labels`, `group_edges`; w silniku `_group_cells` i parametr `grout_layout` (None = domyślny). Poziomy 2 i 3 działają dla wszystkich 49 kształtów; poziom 1 bez zmian (goldeny te same).
- `group_edges`: identyczne krawędzie paruje wprost, resztę tnie w narożnikach sąsiadów i pyta mapę etykiet, jakie kafle leżą po obu stronach. Test porównuje wynik z prawdą rastrową dla 153 układów.
- `hexagon`, `triangle`, `kites`: domyślny układ inny niż dawny; dawny to układ 0.
- 16K: grupy i granice razem do ok. 20 s; dłużej tylko `koch_snowflake` (niezmierzone w 16K). `penrose_p2` 54 s i `girih` to koszt samej geometrii.
- Etap 2 (GUI) zrobiony: przyciski Each tile / Groups / Super-groups, miniatury układów (`grout_preview.layout_thumbnail`), wybór na kształt w `ui_prefs["layouts"]`, „Colour groups” dla wszystkich, `borders.group_layout` w JSON ustawień renderu. Miniatury widać tylko, gdy grupy są obrysowane lub pokolorowane. `koch_snowflake`: 3 miniatury ok. 14 s (reszta do ok. 4 s).
- Pułapka CTk: `CTkButton` utworzony bez obrazka nie pokaże obrazka ustawionego później przez `configure(image=...)`; daj pusty obrazek na start.
- Etap 3 zrobiony: CLI `--grout-layout` (tylko z `--grout` i poziomem 2-3), w nazwach batcha `-L2-G<n>`; układ 0 bez dopisku, bo tak wyglądały dawne pliki. README EN/PL. `gen_group_proposals.py` korzysta z `shape_groups`. Porównano ze starym generatorem: układy w silniku odpowiadają obrazkom, z których wybierał user (różni je tylko przesunięcie wzoru).

[2026-12-29] **Wybór układu grup, kolorów schematu i motywu GUI: decyzje usera**
- User dostaje w GUI WSZYSTKIE warianty (nic nie odrzucone); poniżej tylko wartości domyślne. Numery jak w `src/tools/gen_group_proposals.py` i `output/propozycje_s8/index.html`; 0 = układ sprzed zmian.
- Domyślne kolory schematu = 4 (ocean z żółtym), motyw GUI = 3 (tłoczenie).
- Domyślne układy: ammann_beenker=3, braid=2, brick_wall=2, cairo=2, dragon=3, escher_hex=2, floret=1, gereh=1, girih=1, gosper=1, hexagon=1, hexagon_romb=1, kites=3, koch_island=2, koch_snowflake=1, moire=2, nautilus=1, pebbles=3, penrose=0, penrose_p2=2, phyllotaxis=2, pinwheel=2, poincare=0, puzzle_classic=2, puzzle_hex=1, puzzle_ribbon=2, pythagorean=2, rectangle_3x1=2, rhombitrihex=1, romb=3, rosette=3, scales=2, rosette_fractal=2, sierpinski=2, spectre=3, square=0, weave=1, voronoi=3, voderberg=2, trunc_square=2, trunc_hex=3, truchet_hex=1, truchet=1, triangle=3, sunflower_soft=3, sunflower_rings=1, sunflower_grande_inverse=3, sunflower_grande=2, stagger_tri=2.
- Plan GUI: (B) pod „Tile Borders” przyciski kafel/grupy/supergrupy i miniatury układów wybranego kształtu, wybór pamiętany osobno dla kształtu, zapisywany w ustawieniach renderu i dostępny w CLI; (C) próbki kolorów nad podglądem, tylko przy schemacie, plus przełącznik „Koloruj grupy”; (D) okno „Wygląd” z panelu bocznego, zmiana bez restartu. Kolejność: C, D, B.
- PUŁAPKA dla (B): propozycje rysują granice z mapy etykiet; `classify_edges` paruje identyczne krawędzie, więc w `girih`, `voderberg`, `pinwheel`, `koch_snowflake` itd. styk bez pary dostałby poziom 3.
- PUŁAPKA: Pillow `polygon` gubi całe wiersze przy krzywych konturach; w mapach etykiet używać `cv2.fillPoly` z `shift=4`.

<!-- dawna sekcja: Architektura -->
[2026-07-19] **Grout: 10 stylów kreski + paleta 12 kolorów** (commit `8945009`; propozycje `86975a5`)
- `src/grout.py`: `draw_grout(style=…, color=…)` — `solid` = klasyczna ścieżka BIT-IDENTYCZNA (test `test_solid_default_is_the_classic_pass`); 10 stylów — AKTUALNA LISTA i zasada całych krawędzi: „Rozwiązane problemy” [2026-12-29]; pierwotnie (zigzag, squiggle, double, stitch, beads, rope, bevel, neon, kintsugi, brush) przez `_draw_grout_styled`: syntezatory per-segment do masek L per warstwa koloru (bevel światło/cień, neon halo+rdzeń, kintsugi złoto+blik, beads obwódka+wypełnienie), kompozycja w kolejności deklaracji; ta sama maszyneria ss=4+BOX+paste-with-self co solid
- `GROUT_COLORS` (12, default black) + `resolve_color`/`color_names`/`style_names` (single source of truth dla GUI/CLI). CLI: `--grout-style`/`--grout-color` + sufiks batch tylko przy niedomyślnych; GUI: 2 menu, działają też w preview
- Determinizm: faza/jitter z crc32 kwantowanych końcówek segmentu (zero RNG); amplitudy/okresy skalują się z szerokością poziomu (presety spójnie przeskalowują wzór); segmenty krótsze niż okres degradują do cienkiej kapsuły solid (gęste szwy łukowe zostają czystą linią)
- Narzędzie propozycji stylów: `gen_grout_style_proposals.py` (NIE mylić z `gen_grout_proposals.py` 2026-07-05 = poziomy L1/L2/L3)

<!-- dawna sekcja: Architektura -->
[2026-12-29] **Podgląd ramek na żywo (S4)** — zdjęcie dopasowywane BEZ fugi (`_base_p` w `gui.py`), fuga nakładana przez `SmartEngine.overlay_grout` (bit w bit = render z fugą). Gap wymaga renderu → schemat. Osobny `PreviewRenderer(serial=True)` dla ramek. Render zdjęcia nadal tylko przyciskiem. Geometria działa bez indeksu: `SmartEngine.__new__(SmartEngine)`.

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **Style fugi na łukach (S3)** — wzór rysowany per segment rozpada się na krzywych (scales: 2961 segmentów = 411 krawędzi). `_join_edges` łączy segmenty w krawędź kafla, `_Edge.at(t, off)` adresuje ją długością łuku. Lista stylów: zigzag, sinusoid (dawny rope), double, stitch, beads, rope (nowy), bevel, neon, kintsugi, taper; squiggle/brush usunięte; calligraphy najpierw odrzucone, DODANE 2026-12-29 na życzenie usera. PUŁAPKA: `koch_snowflake` ma 168 tys. podpikselowych segmentów na 760x560 (sąsiednie płatki przybliżają szew różnie) — `_merge_subpixel`; w 16K ramki nadal ok. 20-60 min (szacunek).
- PUŁAPKA: kolejność segmentów w `draw_grout` MA znaczenie dla pikseli AA na stykach (paste-with-self nie jest symetryczne), więc zmiana poziomów = różnice na ok. 0,1% pikseli.

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **Podwójna fala w `sinusoid`** — gdzie długi bok kafla styka się z dwoma krótszymi (11 kształtów: brick_wall, pythagorean, weave, braid, sierpinski, nautilus, pinwheel, stagger_tri, gereh, girih, voderberg), szew trafiał do rysowania DWA razy; `solid` to ukrywa, wzór nie. `_split_tees` tnie takie boki w narożnikach sąsiadów (16K: 2-8 s) dla wszystkich stylów poza `bevel` (cieniuje każdą stronę osobno, chce całych boków) i `solid`.
- `sinusoid`: całkowita liczba półkoli na krawędź (wcześniej przerwa na końcu), fala wygasza się przy narożniku wg kąta (`_corner_slopes`).

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **Poziomy fugi w `penrose` (S5)** — suma współrzędnych klucza wierzchołka (Z^5) daje klasy 0..3, każdy romb ma dokładnie JEDEN wierzchołek klasy 0 lub 3 → dokładny podział na gwiazdę/łódkę/sześciokąt (poziom 2). Poziom 3: centra z okna akceptacji w przestrzeni prostopadłej skalowanego o phi^-2. PUŁAPKA: współrzędna prostopadła to `K + gamma` (znak plus), minus daje nieregularne grupy.
