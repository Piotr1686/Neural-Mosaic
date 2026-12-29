# Fuga (grout) i podgląd ramek

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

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
