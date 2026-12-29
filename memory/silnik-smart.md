# SmartEngine: dopasowanie, maski, kara za powtórzenia, szum

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Architektura -->
[2026-04-18, zaktualizowano 2026-04-18] **SmartEngine — dopasowanie kolorowe (LAB 5×5)**
- Silnik w `src/engine_smart.py` używa 75-wymiarowego wektora cech (siatka 5×5 w przestrzeni CIELAB)
- Indeks buduje `src/indexer_smart.py` → `data/smart_index.pkl`; schema_version="5x5", feature_dim=75
- Dopasowanie przez `cKDTree` + `cdist` (euclidean), chunk_size=500, top-50 kandydatów
- Spatial anti-repetition: `cKDTree` po współrzędnych kafelka, search_radius = 3.5×base_s (od 2026-12-29; 1.5 dla bibliotek < 5000 zdjęć, `no_repeat_radius()`)
- Obsługuje **50 geometrii** — jedyne źródło prawdy to `SHAPE_MODES` w `engine_smart.py` (kolejność ALFABETYCZNA od 2026-07-26); nie duplikuj listy w kodzie ani w dokumentach, czytaj przez `shape_names()`
- Geometria `kites` = deltoidalna trójheksagonalna: każdy spłaszczony heksagon dzielony na 6 latawców, każdy latawiec = osobny sektor/zdjęcie (per-tile, deterministyczne, bez RNG). Zastąpiła stary tryb `kite` (8-kite "hat" z losową orientacją) — 2026-06-30
- LIBRARY_DIRS: data/library_starter/tiles, library_public, library_extended, library_private
- Blokada renderowania przy niezgodnym indeksie (hard block jeśli dim≠75 lub schema≠"5x5")
- Post-processing: Color Blend (0–30%, Image.blend) + Tile Tint (0–40%, RGB mean shift)
- WAŻNE: po zmianie 3×3→5×5 istniejący smart_index.pkl jest niekompatybilny — wymaga przebudowy!

<!-- dawna sekcja: Architektura -->
[2026-07-08] **Dopasowanie świadome maski — plan jakości 1+2+3 WDROŻONY** (commity 3dd42d9, 0d2c5f8)
- `create_mosaic`: zapis JPEG z `subsampling=0` (4:4:4) — mozaika to tysiące ostrych granic kolorów, domyślne 4:2:0 rozmywało chrominancję na szwach/fugach
- `_mean_fill_outside_mask` rozszerzone na gałęzie grid (standardowa + hexagon_romb composite) — wcześniej tylko kites/spectre; triangle miał ~50% bboxa zanieczyszczone treścią sąsiadów
- `_mask_cell_weights` + **ważony re-scoring top-K**: wagi = pokrycie maską komórek 5×5 (BOX, ten sam kernel co cechy), normalizacja do średniej 1.0 (balans freq_penalty zachowany); maska pełna → None → square bit-w-bit; edge-dimy z wagą 1.0; `wmask` także w `_polygon_sector` (kształty S2+ dostają za darmo)
- DECYZJA ARCHITEKTONICZNA: re-scoring top-K ZAMIAST sqrt(w)-przed-GEMM — wiele masek w jednym renderze (triangle norm/flip, hexagon_romb×3, kites×6, spectre per sektor) wymagałoby kopii biblioteki per maska; GEMM/`_euclid_f32` nietknięty → inwariant A1 („prawdziwy euklides") bezpieczny
- Empiria (0013.jpg, triangle 2K): deltaE LAB do oryginału 9.27→8.46 (~9% skumulowane); czas renderu bez regresji; goldeny: 7 regen. (celowo), square/False niezmieniony przez OBIE zmiany = dowód izolacji ścieżki GEMM
- Punkt 4 planu: WDROŻONY 2026-07-09 — patrz wpis niżej (UWAGA: pierwotne założenie „re-fetch picsum po seedzie" okazało się błędne — seed dryfnął; głównym źródłem odzysku jest COCO)

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **Ciemna obwódka kadru (S2)** — kafle przecinające kadr były uśredniane z czarnym paddingiem w TRZECH kopiach kodu (kites, spectre, `_polygon_sector`). Teraz jedna `_sample_masked_sector`: średnia i wagi tylko z WIDOCZNEJ części maski, kafel bez widocznych pikseli pomijany. `dists_w_*` to od S2 prawdziwe odległości, nie kwadraty (koszt: 5-12% mniej unikalnych kafli w kształtach maskowanych). `forbidden_indices` zmierzone: całe pasmo zakazane w 0,1-1,7% sektorów, ograniczanie zbędne.

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **P1-P3 wdrożone (S6b)** — P1: bez ramek płótno startuje od zdjęcia (Gap: czerń). P2: próbka rombu brana tam, gdzie jest malowana. P3: `NO_REPEAT_RADIUS` 3,5.
- Pełna biblioteka (455 tys., 4K): powtórzenia wśród 24 sąsiadów 5-15% → 0-0,3%, mediana dE +0,10..0,20 (więcej niż szacowane w audycie <0,1). `hexagon_romb` dE 4,58.
- ⚠ **Mała biblioteka nie udźwignie 3,5:** Starter (500) mediana dE +1,1..2,3, p95 +7..10; 2000 zdjęć p95 +9..11; 5000 już +4. Stąd próg `SMALL_LIBRARY = 5000`. Lista top-200 nigdy się nie wyczerpała: psuje się dobór koloru, nie sam zakaz.
- ⚠ Goldeny NIE widzą P3 (ich biblioteka jest mała, więc ma promień 1,5; `square` bit-w-bit). P3 pilnuje `tests/test_seams_and_repeats.py`.
- Mapa sąsiadów to teraz tablice int32: w 16K `hexagon_romb` 605 → 99 MB. Promień jest częścią klucza cache.
- PUŁAPKA METRYKI: trzy romby `hexagon_romb` mają wspólny środek, więc „pierwszy sąsiad = ja sam" jest fałszem; wykluczać po indeksie.

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-08-20] **Szum w niebie NAPRAWIONY — pasmo wierności koloru dla kary antypowtórzeniowej** (commit `4b675cc`; 574 testy; zamyka punkt ① z 2026-07-26)
- **Wada:** kara `used_counts**2 * freq_penalty * 0.001` była NIEOGRANICZONA, więc licznik w końcu przerastał dowolną różnicę odległości w top-K. W płaskim niebie spychało to wybór poza wszystkie pasujące kafle, aż do ciemnych.
- **Naprawa:** kara dostaje budżet `freq_tolerance_de` (ΔE na komórkę cechy, domyślnie 2,0) wokół najlepszego dopasowania w sektorze; przestawia kandydatów WEWNĄTRZ pasma, nigdy nie wypromuje kandydata spoza.
- ⚠ **Pasmo MUSI być absolutne, nie ułamkiem `d_best`** (plan zakładał względne — pomiar to obalił). Względne zawodzi po OBU stronach: zapada się przy dopasowaniu niemal dokładnym (`d_best`→0 wyłącza karę; zmierzone: pasmo 10% objęło 2 kafle z 41) i **rozdyma się tam, gdzie dopasowanie jest słabe** — dając karze najwięcej swobody dokładnie w obszarach, które ma chronić.
- **Przelicznik ΔE→dystans WYPROWADZONY:** cecha to 5×5 średnich LAB z `L/100` ⇒ jednorodna różnica ΔE jasności to `sqrt(25)·ΔE/100 = ΔE·0,05`. Por. wpis o `rosette_fractal` — ta sama klasa dyscypliny.
- ⚠ **Nasycenie miękkie `w·p/(p+w)`, NIE twarde `min(p,w)`:** twarde obcięcie parkuje wszystkich nadużywanych kandydatów na tym samym wyniku, a remis po indeksie karmi wtedy w kółko jeden kafel — odtwarza wadę, którą kara zwalcza.
- ⚠ **`dists_w_*` (ścieżka maskowana) to KWADRATY** odległości ważonych, a GEMM zwraca prawdziwe euklidesowe — próg dodaje pasmo liniowo i podnosi do kwadratu.
- **Wynik @8K:** ciemne 6,52%→1,30%, sky_std 10,93→5,23, dE 17,34→14,21, max powtórzeń 218 (fp=0)→118. **Cel z planu (szum na poziomie fp=0 PRZY max≲10) NIEOSIĄGALNY tym pokrętłem — to granica biblioteki**, nie scoringu (~800 kafli w wąskim ΔE od koloru nieba). Zdobycz jest jakościowa: `freq_penalty` działał BINARNIE, teraz jest ciągłe pokrętło szum↔powtarzalność.
- ⚠ **Drugi, niezależny mechanizm sięgania po zły kafel:** `forbidden_indices` (+1e6, zakaz sąsiedzki). Pasmo go NIE ogranicza — to on daje resztkowe 0,72% ciemnych przy karze całkiem wyłączonej. Przy małej bibliotece wyczerpuje dobre kafle (pułapka przy fixture'ach testowych).
- **Fixture goldenów przypina `freq_tolerance_de` jawnie** ⇒ strojenie domyślnej nie unieważnia hashy.

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-07-21] **Trzy wady wykryte dopiero na realnym renderze 8K** (input airshow, edge-aware, grout thin)
- **Czarny padding częściowego cropu krawędziowego zatruwa dopasowanie LAB** → ciemne slivery na offsetowych krawędziach. `brick_wall` przesuwa co drugi rząd o `base_s//2`, więc przy lewej krawędzi powstaje pół-cegła `c=-1` (x od −38); widoczne 37 px, reszta kanwy była wypełniana `(0,0,0)` PRZED liczeniem cechy → mediana leci w czerń → dopasowany ciemny kafel, odcina się od nieba. `square` nie ma wady (skrajne kafle w pełni poza kadrem → pomijane `safe[2]<=safe[0]`). FIX: mean-fill reszty kanwy kolorem średniej cropu + paste w PRAWDZIWEJ pozycji `(safe[0]-px, safe[1]-py)` (branch grid + hexagon_romb). `_polygon_sector`/kites/spectre już pastowały z poprawnym offsetem — nietknięte. Zmienia dopasowanie krawędzi → goldeny `square`+`hexagon_romb` zregenerowane (4 hashe, udokumentowane w test_golden_shapes.py)
- **Grout hierarchiczny rysuje stopniowane L1<L2<L3 NAWET przy „each tile" (poziom 1)** — `square`/`hexagon` pokazywały granice grup 3×3/9×9 i 7-kwiaty jako ciężkie linie, mimo że user wybrał poziom 1. `min_level` tylko UPUSZCZA poziomy poniżej; przy 1 nic nie upuszcza, więc L2/L3 (grubsze) widoczne. FIX w `_apply_grout`: przy `min_level==1` rysuj UNIFORM (wszystkie szwy = szerokość L1), jak flat shapes i jak opisuje GUI „1 = every tile"; gradacja zarezerwowana dla jawnego poziomu ≥2. META: schemat/preview groutu nie ujawnia tego — trzeba realnego kadru
- **Presety grubości wybrane A/B na realnym 8K:** thin/medium/thick L1 = **1/3/5 px** @ base_s=75 (poziom 1 uniform). `base_s = int(100·tile_scale)` = 75 NIEZALEŻNIE od rozdzielczości ⇒ wygląd groutu względem kafla identyczny na 2K/4K/8K/16K; porównanie szerokości można robić przy tanim 4K i jest wierne 8K. `draw_grout` wspiera float szerokości przez `round(wd·ss)` (ss=4), ale `scale_widths` zaokrągla do int. Narzędzie porównawcze: baza render RAZ (grout=None → tint+blend bez groutu), nakładka 1..10 px na kopiach; wycinek Z NIEBA (kontrast) + montaż ≤2000 px (żeby podgląd nie pomniejszył 1 px)

<!-- dawna sekcja: Aktywne TODO (długoterminowe) -->
[2026-08-15] **Szum w niebie ROZSTRZYGNIĘTY pomiarowo — to `freq_penalty`, nie blend/tint** (→ NAPRAWIONE 2026-08-20, patrz „Rozwiązane problemy")
- **Sweep blend/tint = ślepa uliczka.** `square` @2K, blend ∈ {0,10·0,20·0,30} × tint ∈ {0,10·0,25}: monotonicznie, BEZ kolana. Maksimum dozwolonego zakresu (0,30/0,25) daje `sky_std` 6,43 przy 8,89 dla 0/0 — tylko **−28%** i wciąż **4,9× oryginał** (1,307). Nie wracać do strojenia blend/tint jako lekarstwa na szum.
- **Grout zanieczyszczał metrykę.** `draw_grout` rysuje PO blendzie jako twarda nakładka (świadoma decyzja, komentarz w `_do_render`), więc czarne linie L\*≈0 w niebie L\*≈69 wchodzą wprost do `sky_std`: grout „thin" = **~32% wariancji** płata (8,891 z groutem vs 7,352 bez, przy identycznych ustawieniach). Wszystkie 50 mozaik z analizy 26.07 renderowano z groutem ⇒ teza „wada wspólna dla wszystkich kształtów" była częściowo pomiarem fug. **Każdy pomiar jakości dopasowania rób z `grout_preset=None`.**
- **Winowajca: `freq_penalty`** (człon `used_counts**2 * fp * 0.001`). W płaskim niebie sąsiednie sektory mają niemal te same cechy ⇒ tę samą listę top-50; kara kwadratowa + twardy zakaz `forbidden_indices` spychają wybór w dół listy, aż silnik bierze kafle ciemne. Bez groutu i post-processingu: `sky_std` 7,352 (fp=30) → 5,048 (fp=10) → 3,644 (fp=0) @2K.
- **PUŁAPKA SKALI — wnioski z 2K NIE PRZENOSZĄ SIĘ.** @8K (8034 komórek zamiast 546) fp=10 daje **−1,6%** (10,933 → 10,758), czyli nic; dopiero fp=0 schodzi do 3,958 (2,94× oryginał, ciemne piksele 6,52% → 0,72%, dE 17,34 → 13,33), ale kosztem powtarzalności: max użyć jednego kafla **218** z 8034 i top-10 kafli = 17,3% wklejeń (przy fp=30: max 5, top-10 = 0,6%). Efekt jest binarny, nie ciągły — przy małej liczbie komórek liczniki nie zdążą wystrzelić i kara wygląda na łagodną. **Nigdy nie kalibruj `freq_penalty` na 2K.**
- **Kierunek naprawy (NIEwdrożony, do decyzji usera):** nie strojenie stałej, lecz **ograniczenie kary tolerancją** — stosować ją tylko wśród kandydatów w paśmie ΔE od najlepszego, żeby nie mogła wypchnąć wyboru poza próg wierności koloru. Alternatywy: większe top-K dla płaskich rejonów, skalowanie kary liczbą komórek/rozmiarem biblioteki. Dotknie WSZYSTKICH renderów ⇒ regeneracja goldenów.
