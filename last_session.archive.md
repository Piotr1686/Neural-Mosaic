## ═══ Sesja zarchiwizowana [2026-12-29 13:40] ═══

# last_session.md

**Sesja:** 2026-12-28 · ~22:30 - 2026-12-29 00:05
**Status:** ✓ Zakończona poprawnie
**Punkt odniesienia (git):** c94028e @ main (9 commitów przed origin/main, bez pusha)

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**Wdrożyć P1-P3 z audytu kształtów wg `PLAN_POPRAWKI.md`, sekcja „S6b" (model: Opus, `/model opus`).**

Zlecone wprost przez usera. Wszystko w `src/engine_smart.py`, jeden commit, jedna regeneracja goldenów:
1. **P1:** `_do_render`, płótno `final_mosaic` startuje od `target.convert("RGBA")`, gdy `border_mode` jest False (Gap: czerń zostaje).
2. **P2:** `hexagon_romb`, usunąć `sample_offsets` (podwójne przesunięcie próbki).
3. **P3:** `search_radius` 1,5 → 3,5 x `base_s` jako nazwana stała; NAJPIERW sprawdzić małą bibliotekę (ok. 500 zdjęć) oraz czas i RAM mapy sąsiadów w 16K.
4. Testy, `python -m src.tools.regen_goldens`, `--check` z innym PYTHONHASHSEED, pełny pytest.
5. README EN i PL, linia 311: promień ~1,5x → 3,5x. MEMORY.md, linia o `search_radius`.

Kontekst: trzy poprawki sprawdzono na kopii silnika (`output/audyt_s6/exp.py`), efekty są w
`RAPORT_KSZTALTY.md`. Muszą wejść przed S7, bo galeria będzie renderowana od nowa.
Tym razem zmieni się także golden `square` bez ramek (P3), to oczekiwane.

---

## Co zrobiono w tej sesji

- ✓ **S0** (`9458fa5`): goldeny 5 brakujących kształtów, 49/49; `docs/index.html` "all 49".
- ✓ **S1** (`a473d98`): GUI: mirror/edge-aware wykluczają się bez blokowania, stany menu fugi, zapis ustawień renderu do JSON.
- ✓ **S2** (`b5baaa5`): kafle brzegowe dopasowane tylko do widocznej części, prawdziwe odległości; 74 goldeny zregenerowane.
- ✓ **S3** (`7ad9a61`): style rysowane na całych krawędziach; neon, bevel, rope, sinusoid, taper, double.
- ✓ **S4** (`d6551e5`): podgląd ramek na żywo, schemat z geometrii silnika.
- ✓ **S5** (`7ffba53`): poziomy 2 i 3 fugi w `penrose`.
- ✓ **S6** (`c94028e`): audyt 49 kształtów, `RAPORT_KSZTALTY.md`.
- ✓ Plan S6b dopisany do `PLAN_POPRAWKI.md`.
- Stan testów po S5: 702 przechodzą (później zmieniały się tylko dokumenty).

**Checkpoint 2026-12-29 (kolejna sesja, trwa):**
- ✓ **S6b** (`203644a`, lokalnie, bez pusha): P1 (szwy bez czerni), P2 (`hexagon_romb`), P3 (promień powtórzeń 3,5; biblioteki < 5000 zdjęć zostają przy 1,5), mapa sąsiadów w 16K 605 → 99 MB.
- ✓ 44 z 98 goldenów zregenerowane, nowe `tests/test_seams_and_repeats.py`; 710 testów przechodzi. README EN/PL, MEMORY.md i PLAN_POPRAWKI.md zaktualizowane.

## Co zostało (backlog sesji)

- ⟳ **S7**, Sonnet (`/model sonnet`): NASTĘPNY KROK, S6b już zrobione. Galeria (user wybiera 6-8 mozaik i renderuje je na nowym silniku), opis k-d tree, teksty postów.
- ⟳ Po S7 przypomnieć: tag Google Search Console, potem backlinki (`PLAN_SEO.md`).
- ⟳ P4 (odpryski na brzegu kadru w voronoi/pebbles/phyllotaxis/sunflower): niesprawdzone.
- ⟳ `zigzag`, `stitch`, `kintsugi` na łukach nadal upraszczają się do linii; można przenieść na `_join_edges`.
- ⟳ (przeniesione) Dosypanie zdjęć, reindeks i ponowna kalibracja `freq_tolerance_de`; po P3 mniej pilne.
- ⟳ (przeniesione) Nieaktualne `assets/examples/*.jpg` i `docs/tiles/`: załatwi S7. PLAN_FRACTAL F1a. Hero panorama nieopublikowana.

## Aktywne pliki

- `PLAN_POPRAWKI.md`, `RAPORT_KSZTALTY.md`
- NOWE (S6b): `tests/test_seams_and_repeats.py`
- `src/engine_smart.py`, `src/grout.py`, `src/gui.py`, `src/preview.py`
- NOWE: `src/render_settings.py`, `src/grout_preview.py`, `tests/test_render_settings.py`, `tests/test_edge_sampling.py`, `tests/test_grout_preview.py`
- Poza gitem: `output/grout_proposals/s3`, `output/grout_proposals/s5`, `output/audyt_s6`

## Otwarte pytania

- **P5:** czy zostawić wszystkie `sunflower_*` i `phyllotaxis` (bez ramek bardzo podobne)? Decyzja usera.
- P3 przy małej bibliotece (Starter): czy promień trzeba zmniejszać? Do zmierzenia w S6b.
- GUI po S1/S4 sprawdzone skryptem, nie wzrokowo: user ma obejrzeć układ i podgląd na żywo.

## Do MEMORY.md (przeniesiono)

- Architektura: podgląd ramek na żywo (S4).
- Rozwiązane problemy [2026-12-29]: obwódka kadru, style na łukach, poziomy `penrose`, audyt 49 kształtów.
- Sprostowane wpisy: lista stylów fugi, PNG schematów.

## ═══ Sesja zarchiwizowana [2026-12-29 00:02] ═══

# last_session.md

**Sesja:** 2026-08-20 · ~21:20-23:05
**Status:** ✓ Zakończona poprawnie
**Punkt odniesienia (git):** 68c8b33 @ main (zsynchronizowane z origin/main — push wykonany)

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**Dosypać zdjęcia do biblioteki, przebudować indeks (`python -m src.indexer_smart`),
a POTEM przemierzyć `freq_tolerance_de` sondą przy nowej bibliotece.**

Konkretnie, w tej kolejności:
1. User dokłada zdjęcia do `data/library_public/tiles/` (dziś 421 296 + 32 370 private).
2. `python -m src.indexer_smart` → nowy `data/smart_index.pkl` (bez tego silnik
   nowych kafli NIE widzi).
3. Sweep: sonda `freqtol_probe.py` (scratchpad, patrz niżej) na `--res 8K`,
   wartości `freq_tolerance_de ∈ {0.5, 1.0, 2.0, 4.0, 8.0}`, `freq_penalty=30`,
   `grout_preset=None`, bez blend/tint.
4. Ustawić `DEFAULT_FREQ_TOLERANCE_DE` w `src/engine_smart.py:63` na wybraną
   wartość. **Goldenów NIE trzeba regenerować** — fixture przypina 2.0 jawnie
   (`tests/test_golden_shapes.py:309`).

Kontekst: kalibracja z tej sesji oparła się o granicę BIBLIOTEKI, nie scoringu —
żeby zejść poniżej ~118 powtórzeń przy zachowaniu czystego nieba, brakowało kafli
w wąskim ΔE od koloru nieba. Dosypanie zdjęć przesuwa całą krzywą kompromisu,
więc kalibracja zrobiona PRZED reindeksem byłaby wyrzucona.

⚠ User zdecydował, że **NIE renderuje 50 kształtów** — zrobi własne rendery do
galerii README z nowych zdjęć. `output/shapes/` to materiał audytowy z lipca,
nigdzie niepodpięty; nie odtwarzać go i nie pisać drivera batcha.

---

## Co zrobiono w tej sesji

### 1. Kara antypowtórzeniowa ograniczona pasmem ΔE (commit `4b675cc`, 574 testy)

- ✓ **Wdrożone `freq_tolerance_de`** — budżet koloru (ΔE na komórkę cechy,
  domyślnie 2,0) wokół najlepszego dopasowania w sektorze. Kara przestawia
  kandydatów WEWNĄTRZ pasma, nigdy nie wypromuje kandydata spoza.
- ✓ **Plan z 15.08 skorygowany pomiarem: pasmo jest ABSOLUTNE, nie względne.**
  Względne zawodzi po obu stronach — zapada się przy dopasowaniu niemal
  dokładnym (zmierzone: pasmo 10% objęło 2 kafle z 41) i rozdyma się tam, gdzie
  dopasowanie jest słabe, dając karze najwięcej swobody w obszarach, które ma
  chronić.
- ✓ **Przelicznik ΔE→dystans wyprowadzony**, nie dobrany: `sqrt(25)·ΔE/100 = ΔE·0,05`.
  Kontrola: ciemny kafel `d=3,91` przy `ΔL≈65` → `5×0,65=3,25` + chroma ✓.
- ✓ **Nasycenie miękkie `w·p/(p+w)`** zamiast twardego `min(p,w)` — twarde
  obcięcie parkuje nadużywanych na tym samym wyniku, a remis po indeksie karmi
  wtedy w kółko jeden kafel.
- ✓ **Sonda z poprzedniej sesji odzyskana ze scratchpada** i użyta jako
  instrument — odtworzyła zapisane liczby z 15.08 co do cyfry (10,933 / 10,758 /
  3,958; max 5 / 7 / 218), więc pomiary są wprost porównywalne.
- ✓ **Kalibracja @8K** (freq_penalty=30, bez groutu, oryginał sky_std 1,346):

  | `freq_tolerance_de` | sky_std | ciemne% | dE | max powtórzeń |
  |---|---|---|---|---|
  | stare (bez ograniczeń) | 10,933 | 6,52 | 17,34 | 5 |
  | 0,5 | 3,951 | 0,72 | 13,48 | 164 |
  | 1,0 | 3,971 | 0,73 | 13,68 | 150 |
  | **2,0 (domyślne)** | **5,227** | **1,30** | **14,21** | **118** |
  | 4,0 | 7,925 | 3,44 | 15,10 | 70 |
  | 8,0 | 9,581 | 4,57 | 16,51 | 18 |

- ✓ **Uczciwy wynik: cel z planu (szum na poziomie fp=0 PRZY max≲10) jest
  NIEOSIĄGALNY tym pokrętłem** — to granica biblioteki. Zdobycz jakościowa:
  `freq_penalty` działał binarnie (5 vs 218 użyć), teraz jest ciągłe pokrętło.
- ✓ **Refaktor scoringu na jeden przebieg** (zamknięcie per sektor dokładało
  ~14 mln wywołań przy 16K) — zweryfikowany **bit-w-bit** na renderze 8K.
- ✓ Domyślna wyciągnięta do `DEFAULT_FREQ_TOLERANCE_DE` (była w dwóch miejscach).
- ✓ **7 nowych testów** (`tests/test_freq_tolerance.py`), w tym test kontrolny
  dowodzący, że fixture nadal odtwarza starą wadę przy `tol=1e9`.
- ✓ **90 goldenów zregenerowanych**; fixture przypina wartość jawnie.
- ✓ README EN+PL: wzór scoringu w linii 312 był nieaktualny.

### 2. Cull `bloom` + rename `escher_hex` (commit `68c8b33`, 568 testów)

- ✓ **`bloom` USUNIĘTY**, rejestr 50 → **49**. Przechodził bramkę odrębności na
  GEOMETRII (kąt Lucasa), a mimo to był duplikatem pod zdjęciami (dE 11,47 vs
  11,44). **Kryterium przyjęte na stałe: kształt zasługuje na slot, jeśli różni
  się w MOZAICE, nie na diagramie.**
- ✓ **`escher_lizard` → `escher_hex`** (wybór usera) — sama nazwa, geometria
  nietknięta.
- ✓ **Audyt kolateralny: 88/88 goldenów BIT-W-BIT** ⇒ regeneracja zbędna.
- ✓ **`src/tools/regen_goldens.py` utrwalony** — czyta bibliotekę, target
  i słownik ustawień wprost z testu, więc nie może się z nim rozjechać.
- ✓ Liczniki zweryfikowane **skryptem przeciw `SHAPE_MODES`**, nie okiem:
  README EN/PL (tabela 5 rodzin sumuje się do 49), `docs/index.html` (title,
  meta, OG, twitter, JSON-LD, lista alfabetyczna), `PLAN_SHAPES`,
  `PLAN_SHAPES_EXTRA`, `MODEL_ROUTING`.
- ✓ Zero sierot w narzędziach propozycji (wg precedensu `kepler_ty`).

### 3. Push zaległości

- ✓ **3 commity z 15.08 wypchnięte** (`7ac8d9c..fb9fe87`) — strona `docs/` jest
  live, ścieżka do weryfikacji GSC odblokowana.

## Co zostało (backlog sesji)

- ⟳ **Tag GSC** — czeka na usera; po otrzymaniu: wstawić do `docs/index.html`,
  commit, push, dać znać kiedy klikać „Zweryfikuj".
- ⟳ **Backlinki (punkt 4 SEO)** — teksty gotowe w `PLAN_SEO.md`, publikacja pod
  nazwiskiem usera, świadomie nietknięte.
- ⟳ **Wybór domyślnej `freq_tolerance_de`** — po obejrzeniu renderu; jedna stała.
- ⟳ **`assets/examples/*.jpg` nieaktualne** (28.04–12.06) — starsze nie tylko od
  zmiany silnika, ale od upgrade'u hi-res (9.07, ostrość +48,7%), naprawy
  czarnego paddingu krawędzi (21.07) i poprawek groutu. User zrobi je sam.
- ⟳ **Galeria live `docs/tiles/` (DZI)** — również sprzed zmiany silnika.
- ⟳ Rekomendacje ②③④⑥ z 2026-07-26 (kształt niewidoczny w całości → crop 1:1
  w galerii; kalibracja `scale`; A/B `sierpinski`; grout=off dla kształtów
  o dużym udziale tuszu). Mierzyć `Σa²/Σa`, NIE medianą pola.
- ⟳ `medium=3px` / `thick=5px` niezweryfikowane na realnym renderze.
- ⟳ Hero panorama — lokalna, nieopublikowana (Wariant C).
- ⟳ (przeniesione) PLAN_FRACTAL F1a.
- ✗ **SKREŚLONE decyzją usera:** batch 50 kształtów + driver
  `render_shapes_batch.py`. `output/shapes/` nie jest nigdzie podpięte.

## Aktywne pliki

- `src/engine_smart.py` — `DEFAULT_FREQ_TOLERANCE_DE` (l. 63), pasmo i scoring
  w `_do_render` (~l. 4210-4290); usunięte `_gen_bloom`/`_LUCAS_ANGLE`.
- `tests/test_freq_tolerance.py` — NOWY (7 testów).
- `src/tools/regen_goldens.py` — NOWY (utrwalona sonda regeneracji).
- `tests/test_golden_shapes.py` — 88 hashy, fixture przypina `freq_tolerance_de`.
- `tests/test_grout_engine.py` — bloom usunięty z `_VORONOI_FAMILY` i bramek.
- `README.md`, `README.pl.md`, `docs/index.html` — 49 kształtów, opis pasma.
- `assets/shape_schemes/escher_hex.png` (był `escher_lizard.png`).
- EFEMERYCZNE (scratchpad): `freqtol_probe.py --res 8K` (sweep ΔE, ta sama
  metryka co `freqpen_probe.py` z 15.08 — **do skopiowania przy kroku 3**),
  `sweep/` z renderami 8K baseline (fp30/fp10/fp00) i tol de005…de080.

## Otwarte pytania

- **Jaka wartość `freq_tolerance_de` po dosypaniu zdjęć?** Tabela wyżej jest dla
  obecnej biblioteki; nowa przesunie krzywą.
- **`forbidden_indices` (+1e6) — drugi, nieograniczony mechanizm.** Pasmo go nie
  dotyczy; daje resztkowe 0,72% ciemnych przy karze całkiem wyłączonej. Czy
  ograniczać go analogicznie? Nie badane.
- **Ścieżka maskowana liczy KWADRATY odległości**, a GEMM prawdziwe euklidesowe —
  próg to uwzględnia, ale sam `freq_penalty` jest w tej ścieżce dodawany do
  wielkości w innych jednostkach (wada sprzed tej sesji, nietknięta).
- **Prawdziwa sylwetka jaszczurki dla `escher_hex`** — możliwa, przestała być
  długiem po rename.

## Do MEMORY.md (przeniesiono)

- **`MEMORY.md` → Rozwiązane problemy, wpis [2026-08-20]** „Szum w niebie
  NAPRAWIONY — pasmo wierności koloru": pasmo absolutne vs względne, wyprowadzenie
  ΔE·0,05, nasycenie miękkie, kwadraty w ścieżce maskowanej, tabela @8K, granica
  biblioteki, `forbidden_indices` jako drugie źródło.
- **`MEMORY.md` → Rozwiązane problemy, wpis [2026-08-20]** „Cull `bloom` + rename
  `escher_hex`": kryterium „różni się w MOZAICE, nie na diagramie", goldeny jako
  instrument audytu kolateralnego, PNG schematu idzie z nazwą, zero sierot,
  lista liczników do aktualizacji.
- **Domknięte w miejscu:** rekomendacje ①, ⑤, ⑦ z 2026-07-26 oznaczone ✓;
  lista odrzuconych kształtów 9 → 10.
- **Pamięć długoterminowa:** `project_freq_penalty_sky_noise.md` (rozszerzony
  o wdrożenie i kalibrację), `project_shape_registry_50.md` (rejestr 49,
  kryterium mozaiki, goldeny jako instrument).

## ═══ Sesja zarchiwizowana [2026-08-15 12:15] ═══

# last_session.md

**Sesja:** 2026-08-15 · ~10:30-12:15
**Status:** ✓ Zakończona poprawnie
**Punkt odniesienia (git):** 7eb3433 @ main (2 commity PRZED origin/main — push nie wykonany)

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**Wdrożyć karę antypowtórzeniową ograniczoną tolerancją ΔE w `_do_render`
(`src/engine_smart.py`, pętla scoringu ok. linii 4247).**

Konkretnie: dziś `score = base_d + used_counts[idx]**2 * freq_penalty * 0.001`
stosuje się do KAŻDEGO z 50 kandydatów top-K bez ograniczenia, przez co w płaskim
niebie kara wypycha wybór poza kafle zbliżone kolorem i silnik sięga po ciemne.
Zmiana: policzyć `d_best = min(base_d)` w danym sektorze i nakładać karę wyłącznie
na kandydatów spełniających `base_d <= d_best * (1 + tol)` (albo `base_d - d_best <=
tol_abs`), a pozostałych nie ruszać — kara nigdy nie może przeważyć nad progiem
wierności koloru. Dobrać `tol` empirycznie: `freqpen_probe.py --res 8K` daje gotową
metrykę (sky_std + ciemne% + dE + powtarzalność z `save_used_tiles` w jednej tabeli).
Cel: sky_std @8K blisko 3,96 (poziom fp=0) przy max powtórzeń ≲ 10 (fp=0 daje 218).

⚠ Zmiana dotknie WSZYSTKICH renderów ⇒ regeneracja goldenów. Przed startem upewnij
się, że user to akceptuje — pomiar jest zrobiony i jednoznaczny, ale sama zmiana
silnika nie została jeszcze zatwierdzona.

Kontekst: to jedyna pozycja blokująca galerię 16K (E8 krok 3). Sesja rozstrzygnęła
pomiarowo, że winowajcą szumu w niebie jest `freq_penalty`, a nie blend/tint —
i że strojenie samej stałej nie działa (fp=10 daje −31% @2K, ale −1,6% @8K).

---

## Co zrobiono w tej sesji

### Szum w niebie — rozstrzygnięty pomiarowo (punkt ① z 2026-07-26 ZAMKNIĘTY)

- ✓ **Sweep blend/tint wykonany** (`square` @2K, PYTHONHASHSEED=1, scale=0.75,
  grout thin/L1, edge_aware=ON, mirror=OFF, 7 renderów z baseline 0/0):
  monotonicznie, **BEZ kolana**. Maksimum dozwolonego zakresu (0,30/0,25) daje
  `sky_std` 6,43 wobec 8,89 przy 0/0 — tylko **−28%** i wciąż **4,9× oryginał**
  (poziom odniesienia zmierzony: **1,307**).
- ✓ **Znaleziony confound: grout zanieczyszczał metrykę.** `draw_grout` rysuje PO
  blendzie jako twarda nakładka, więc czarne linie L\*≈0 w niebie L\*≈69 wchodzą
  wprost do `sky_std`: grout „thin" = **~32% wariancji** płata (8,891 z groutem vs
  7,352 bez, identyczne ustawienia). Wszystkie 50 mozaik z analizy 26.07 miały
  grout ⇒ teza „wada wspólna dla wszystkich kształtów" była częściowo pomiarem fug.
  **Każdy pomiar jakości dopasowania rób z `grout_preset=None`.**
- ✓ **Zidentyfikowany winowajca: `freq_penalty`.** Bez groutu i post-processingu
  @2K: 7,352 (fp=30) → 5,048 (fp=10) → 3,644 (fp=0).
- ✓ **Weryfikacja @8K ODWRÓCIŁA rekomendację.** Przy 8034 komórkach zamiast 546:
  fp=10 daje **−1,6%** (10,933 → 10,758), czyli nic; dopiero fp=0 schodzi do 3,958
  (2,94× oryginał, ciemne piksele 6,52% → 0,72%, dE 17,34 → 13,33), ale max użyć
  jednego kafla skacze **5 → 218** z 8034, a top-10 kafli = 17,3% wklejeń.
  Efekt jest binarny, nie ciągły. **Nigdy nie kalibruj `freq_penalty` na 2K.**

### Widoczność w Google (na wyraźne polecenie usera: „wykonaj wszystkie punkty")

- ✓ **Zdiagnozowane empirycznie**, dlaczego repo nie wychodzi w wyszukiwaniu:
  brak backlinków (~80% problemu), strona Pages była samą aplikacją OSD (zero
  tekstu do indeksacji), osierocone `posts/*.md`, brak sitemapy i zgłoszenia w GSC.
- ✓ **`docs/` przebudowane** (commit `420dd1d`): `index.html` = strona lądowania
  z prozą + canonical/OG/JSON-LD; przeglądarka OSD → **`viewer.html`** (1:1 +
  przycisk Home); wpisy jako HTML z `hreflang` en/pl; `sitemap.xml`; `style.css`;
  `img/` z `og-cover.jpg` 1200×630.
- ✓ **Zweryfikowane wizualnie w Chrome** (lokalny serwer): landing, wpis
  i przeglądarka renderują się poprawnie; 0 złamanych odnośników lokalnych;
  wszystkie 4 URL-e z sitemapy istnieją. Naprawiony zawijający się nagłówek viewera.
- ✓ **Domknięty backlog README** (commit `7eb3433`): tabela kształtów wymieniała
  9 pozycji przy rejestrze 50 → sekcja „Tile shapes"/„Kształty kafelków",
  5 rodzin, 12+15+6+6+11=50. Linki galerii przestawione na `/viewer.html`.
- ✓ **`PLAN_SEO.md`** — diagnoza + instrukcja Google Search Console krok po kroku
  (wersja dla laika) + gotowe teksty 4 postów (Show HN z pierwszym komentarzem,
  r/generative, r/Python, dev.to z canonicalem). **Nic nie zostało opublikowane.**
- ✓ **`C:\Users\plazo\Desktop\Neural-Mosaic_google_console.md`** — samodzielna
  instrukcja GSC na pulpicie usera (z alternatywną metodą „Plik HTML" i listą
  kontrolną). Poza repo, nie wersjonowana.
- ✓ **567 testów przechodzi** (72 s), zero regresji.
- ✓ **2 commity** (`420dd1d`, `7eb3433`) — **BEZ push**.

## Co zostało (backlog sesji)

- ⚠ **PUSH NIEWYKONANY** — `main` jest 2 commity przed `origin/main`. Dopóki nie
  ma pusha, nowa strona NIE jest live, więc weryfikacja GSC nie ma szans przejść.
- ⟳ **Czekam na tag `<meta name="google-site-verification" …>` od usera** —
  po otrzymaniu: wstawić do `docs/index.html`, commit, push, dać znać, kiedy
  klikać „Zweryfikuj" (GitHub Pages przebudowuje ~1-2 min).
- ⟳ **Punkt 4 SEO (backlinki) NIEWYKONANY z rozmysłem** — publikacja szłaby pod
  nazwiskiem usera. Teksty gotowe w `PLAN_SEO.md`, czekają na jego decyzję.
- ⚠ **`output/shapes/…_kites_….jpg` NIEAKTUALNY** — plik z 22.07, geometria
  zmieniona 26.07. Wymaga renderu @8K.
- ⟳ **E8 krok 3: galeria 16K** — wciąż zablokowana, ale blokada zmieniła naturę:
  to już nie „ustalić blend/tint", tylko „naprawić `freq_penalty`".
- ⟳ **Driver renderu wciąż efemeryczny** — `render_all_shapes.py` odtwarzany 3×.
  Rozważyć `src/tools/render_shapes_batch.py`.
- ⟳ Pozostałe rekomendacje z 2026-07-26: usunąć `bloom` → rename `escher_lizard`
  → kalibracja `scale` dla 4 kształtów jednorodnych → A/B `sierpinski` →
  grout=off dla kształtów o dużym udziale tuszu.
- ⟳ medium=3px / thick=5px wciąż NIEzweryfikowane na realnym renderze.
- ⟳ Hero panorama: lokalna, NIE opublikowana (Wariant C odłożony).
- ⟳ (przeniesione) PLAN_FRACTAL F1a.

## Aktywne pliki

- `docs/index.html` — strona lądowania (NOWA rola; był tu viewer).
- `docs/viewer.html` — przeglądarka OSD (przeniesiona z `index.html`).
- `docs/style.css`, `docs/sitemap.xml`, `docs/img/` (7 plików) — nowe.
- `docs/posts/aperiodic-monotile-mosaic{,.pl}.html` — nowe; pliki `.md` ZOSTAJĄ.
- `docs/robots.txt` — komentarz o tym, że plik w podkatalogu projektu jest ignorowany.
- `README.md`, `README.pl.md` — sekcja kształtów + linki na `/viewer.html`.
- `PLAN_SEO.md` — nowy, kanoniczny plan SEO.
- `MEMORY.md` — 2 nowe wpisy [2026-08-15].
- `src/engine_smart.py` — **NIETKNIĘTY** (zmiana `freq_penalty` czeka na decyzję).
- EFEMERYCZNE (scratchpad): `blend_tint_sweep.py` (sweep + sky_std + dE),
  `grout_confound.py` (grout on/off), `freqpen_probe.py --res {2K,4K,8K,16K}`
  (renderuje + liczy sky_std, ciemne%, dE i powtarzalność w jednej tabeli —
  **najbardziej wart utrwalenia**), `repeat_cost.py` (wchłonięty przez freqpen_probe).

## Otwarte pytania

- **Czy zatwierdzasz zmianę kary antypowtórzeniowej w silniku?** Pomiar jednoznaczny,
  ale zmiana dotyka wszystkich renderów i wymusi regenerację goldenów.
- **Kiedy push?** 2 commity czekają lokalnie; bez pusha strona nie jest live.
- **Tag weryfikacyjny GSC** — user miał go wkleić po dodaniu usługi w Search Console.
- **`bloom`** — rekomenduję usunięcie (dE 11,47 vs 11,44 dla `phyllotaxis`);
  user go NIE wskazał, więc został.
- **`escher_lizard`** — rename czy prawdziwa sylwetka? Rekomenduję rename.
- **Kalibracja `base_s`** — przemierzyć średnią ważoną polem `Σa²/Σa`, nie medianą.
- **Publikacja hero panoramy** (Wariant C) — wciąż otwarta.

## Do MEMORY.md (przeniesiono)

- **`MEMORY.md` → Aktywne TODO, wpis [2026-08-15]** „Szum w niebie ROZSTRZYGNIĘTY
  pomiarowo" — komplet liczb 2K/8K, confound groutu, pułapka skali, kierunek naprawy.
- **`MEMORY.md` → Aktywne TODO, wpis [2026-08-15]** „Widoczność w Google" —
  co zrobione w `docs/`, pułapka `robots.txt` w podkatalogu, co zostało dla usera.
- **Pamięć długoterminowa:** `project_freq_penalty_sky_noise.md` (NOWY) —
  freq_penalty jako źródło szumu, grout jako confound pomiaru, zakaz kalibracji
  na 2K; `project_docs_site_seo.md` (NOWY) — nowa struktura `docs/`,
  `index.html` = landing i `viewer.html` = przeglądarka (nie cofać),
  robots.txt w podkatalogu ignorowany.


## ═══ Sesja zarchiwizowana 2026-08-15 12:13 ═══

# last_session.md

**Sesja:** 2026-07-27 · ~21:20-21:48
**Status:** ✓ Zakończona poprawnie
**Punkt odniesienia (git):** e4c0153 @ main (zsynchronizowane z origin/main)

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**Sweep blend/tint na `square` @2K — pomiar szumu w płaskim niebie.**

Konkretnie: wyrenderuj `square` @2K, `PYTHONHASHSEED=1`, scale=0.75,
grout_preset="thin", grout_level=1, edge_aware=ON, mirror=OFF, input
`input/IMG_20220727_095216.jpg` — sześć wariantów: blend ∈ {0.10, 0.20, 0.30}
× tint ∈ {0.10, 0.25}. Dla każdego policz **odchylenie L\* w płacie nieba**
(patch: `[0.03h:0.13h, 0.03w:0.30w]` po konwersji `skimage.color.rgb2lab`,
kanał 0) i porównaj z poziomem odniesienia oryginału = **1,29**. Skrypt
pomiarowy do odtworzenia: `quality.py` ze scratchpada (deltaE + sky std,
opisany w MEMORY.md → Aktywne TODO [2026-07-26] punkt ①).

Kontekst: mozaiki mają szum w niebie **6,3–9,9 vs 1,29 w oryginale (5–8×)** i
jest to jedyna wada **wspólna dla wszystkich 50 kształtów** — czyli tkwi w
dopasowaniu/blendzie, nie w geometrii. Jest to najtańsza dźwignia (zero zmian w
kodzie, metryka gotowa) i **gatuje galerię 16K**: nie ma sensu renderować 50
obrazów @16K przed ustaleniem właściwych blend/tint. Jeśli sweep nie da kolana
— następny podejrzany to `freq_penalty`.

⚠ Rekomendacja moja z sesji 2026-07-26, **wciąż niezatwierdzona przez usera**
— ta sesja była audytem (patrz niżej), nie dotknęła priorytetu. Przed
rozpoczęciem sweepu upewnij się, że to nadal to, co user chce zrobić dalej.

---

## Co zrobiono w tej sesji

- ✓ **Audyt collateral damage cullu 59→50** (`e4c0153`): sprawdzone, na jakie
  PRZEŻYŁE kształty wpłynęło usunięcie 9 kształtów (`077fec3`, sesja
  2026-07-26). Zbudowane domknięcie tranzytywne grafu wywołań (AST) na
  wersji SPRZED usunięcia — 14 kształtów dzieliło helpery z usuniętymi:
  `_sun_arc` → `nautilus`/`scales`/`truchet`/`truchet_hex`/`voderberg`;
  rodzina Voronoi (`_emit_cells`/`_voronoi_cells`/`_lloyd_relax`/
  `_vogel_points`/`_graded_sunflower`) → `bloom`/`pebbles`/`phyllotaxis`/
  `voronoi`/`sunflower_grande`/`sunflower_grande_inverse`/`sunflower_rings`/
  `sunflower_soft`; `_sierpinski_cells`/`_tri_outside` → `sierpinski`.
- ✓ **Wynik: ZERO regresji.** Zbiór faktycznie usuniętych helperów (24)
  pokrył się CO DO JEDNEGO ze zbiorem policzonym jako „wyłączne dla
  usuniętych kształtów" — cięcie było chirurgicznie poprawne.
- ✓ **A/B geometrii** (stary moduł załadowany obok nowego przez
  `importlib.util.spec_from_file_location`, prefiks `src.` obowiązkowy):
  14 zagrożonych kształtów × 3 kadry = **42/42 strumienie wielokątów
  bit-w-bit identyczne**.
- ✓ **Pokrycie kadru** (maska FLOAT ss=4 + shoelace): pole/kadr = 1,0000
  dla wszystkich 14, dziury 0,000% (`nautilus` 0,008% / `voderberg` 0,012%
  = subpikselowa kwantyzacja łuków, znany zaakceptowany precedens).
- ✓ **20 narzędzi `src/tools/gen_*.py`** importują się bez błędu.
- ✓ **Jedna realna wada znaleziona i naprawiona**: docstring `_sun_arc`
  wymieniał 4 konsumentów zamiast 5 (brakował `truchet_hex`). Poprawiony +
  dopięty test `TestSunArcConsumers` (liczy konsumentów z AST, porównuje z
  docstringiem). Bramka **zweryfikowana mutacyjnie** — po celowym usunięciu
  `truchet_hex` z docstringa test czerwienieje.
- ✓ **567 testów przechodzi** (565 + 2 nowe).
- ✓ **Zapisano instrument audytu do pamięci** —
  `project_removal_collateral_audit.md` (domknięcie AST + A/B geometrii jako
  powtarzalna procedura na przyszłe usuwanie kształtów).
- ✓ **Commit + push na origin/main** (`e4c0153`).

## Co zostało (backlog sesji)

- ⚠ **`output/shapes/…_kites_….jpg` NIEAKTUALNY** — plik z 22.07 22:00,
  geometria zmieniona 26.07. Wymaga ponownego renderu @8K (świadomie odłożone).
- ⟳ **README EN+PL: tabela kształtów wymienia 9 pozycji, rejestr ma 50.**
  Na ścieżce krytycznej przed publikacją galerii.
- ⟳ **E8 krok 3: galeria 16K** — zablokowana do czasu rozstrzygnięcia blend/tint
  (patrz NASTĘPNY KROK).
- ⟳ **Driver renderu wciąż efemeryczny** — `render_all_shapes.py` odtwarzany już
  3× ze scratchpada. Rozważyć utrwalenie jako `src/tools/render_shapes_batch.py`.
- ⟳ Rekomendacje z analizy 2026-07-26 (kolejność wg mojej oceny): sweep
  blend/tint → usunąć `bloom` → rename `escher_lizard` → kalibracja `scale`
  dla 4 kształtów jednorodnych → A/B `sierpinski` → grout=off dla kształtów
  o dużym udziale tuszu.
- ⟳ medium=3px / thick=5px wciąż NIEzweryfikowane na realnym renderze.
- ⟳ Hero panorama: lokalna, NIE opublikowana (Wariant C odłożony).
- ⟳ (przeniesione) PLAN_FRACTAL F1a.

## Aktywne pliki

- `src/engine_smart.py` — docstring `_sun_arc` poprawiony (5 konsumentów:
  nautilus/scales/truchet/truchet_hex/voderberg).
- `tests/test_smart_engine.py` — nowa klasa `TestSunArcConsumers` (2 testy):
  domknięcie AST konsumentów `_sun_arc` vs docstring; strażnik przed cichym
  ponownym usunięciem współdzielonego helpera.
- `MEMORY.md` — 1 nowy wpis [2026-07-27].
- EFEMERYCZNE (scratchpad, narzędzia audytu do odtworzenia w razie potrzeby):
  `astdiff.py` (diff funkcji po AST, nie po regexie — regex myli komentarze
  między funkcjami z ciałem), `shared_deps.py` (domknięcie grafu wywołań +
  przecięcie z usuniętymi), `geom_ab.py` (A/B strumienia wielokątów stary/nowy
  moduł), `cover_ab.py` (pokrycie FLOAT ss=4 + shoelace).

## Otwarte pytania

- **Od czego zacząć następną sesję** — wciąż nierozstrzygnięte z 2026-07-26:
  przedstawiłem 6 rekomendacji z priorytetem, user nie wybrał. Ta sesja była
  audytem na wyraźne życzenie usera, nie decyzją o priorytecie.
- **`bloom`** — rekomenduję usunięcie (nierozróżnialny od `phyllotaxis` w
  mozaice: dE 11,47 vs 11,44); user go NIE wskazał do usunięcia, więc został.
- **`escher_lizard`** — rename czy prawdziwa sylwetka? Rekomenduję rename.
- **Kalibracja `base_s`** — przed jakąkolwiek zmianą przemierzyć średnią ważoną
  polem `Σa²/Σa`, nie medianą (mediana kłamie dla kształtów bimodalnych).
- **Publikacja hero panoramy** (Wariant C) — decyzja usera, wciąż otwarta.

## Do MEMORY.md (przeniesiono)

- **`project_removal_collateral_audit.md`** (NOWY, [2026-07-27]): instrument
  audytu „co jeszcze ucierpiało" po usunięciu kształtów — domknięcie
  tranzytywne grafu wywołań AST (przecięcie z usuniętymi = lista zagrożonych)
  + A/B geometrii przez `importlib.util.spec_from_file_location`. Wynik
  audytu cullu 59→50: zero regresji, 14/14 kształtów bit-w-bit identyczne.
  Pułapka narzędziowa: split pliku po `^def` przypisuje komentarze między
  funkcjami do funkcji powyżej — używać `ast.get_source_segment`, nie regexa.
  `ShapeSpec.generator` bywa `None` (legacy grid) — każdy przebieg po
  `SHAPE_MODES` musi to przeskoczyć.

---

## ═══ Sesja zarchiwizowana 2026-07-27 21:48 ═══

# last_session.md

**Sesja:** 2026-07-26 · 21:00-21:55
**Punkt odniesienia (git):** 75cbf8b @ main
**Status:** ✓ Zakończona poprawnie

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**Sweep blend/tint na `square` @2K — pomiar szumu w płaskim niebie.**

Konkretnie: wyrenderuj `square` @2K, `PYTHONHASHSEED=1`, scale=0.75,
grout_preset="thin", grout_level=1, edge_aware=ON, mirror=OFF, input
`input/IMG_20220727_095216.jpg` — sześć wariantów: blend ∈ {0.10, 0.20, 0.30}
× tint ∈ {0.10, 0.25}. Dla każdego policz **odchylenie L\* w płacie nieba**
(patch: `[0.03h:0.13h, 0.03w:0.30w]` po konwersji `skimage.color.rgb2lab`,
kanał 0) i porównaj z poziomem odniesienia oryginału = **1,29**. Skrypt
pomiarowy do odtworzenia: `quality.py` ze scratchpada (deltaE + sky std,
opisany w MEMORY.md → Aktywne TODO [2026-07-26] punkt ①).

Kontekst: mozaiki mają szum w niebie **6,3–9,9 vs 1,29 w oryginale (5–8×)** i
jest to jedyna wada **wspólna dla wszystkich 50 kształtów** — czyli tkwi w
dopasowaniu/blendzie, nie w geometrii. Jest to najtańsza dźwignia (zero zmian w
kodzie, metryka gotowa) i **gatuje galerię 16K**: nie ma sensu renderować 50
obrazów @16K przed ustaleniem właściwych blend/tint. Jeśli sweep nie da kolana
— następny podejrzany to `freq_penalty`.

⚠ Rekomendacja moja, **niezatwierdzona przez usera** — user wywołał /end zaraz
po jej przedstawieniu, bez wyboru punktu startowego.

---

## Co zrobiono w tej sesji

- ✓ **Selekcja finalna: rejestr 59 → 50 kształtów** (`077fec3`). Usunięte
  CAŁKOWICIE z projektu (generatory, `SHAPE_MODES`, goldeny, testy, schematy
  `assets/shape_schemes/`, wpisy w `src/tools/gen_*_schemes.py`, stare mozaiki):
  `rhombs_funnel`, `rhombs_nopole`, `rhombs_star`, `sierpinski_carpet`,
  `sierpinski_d`, `sunburst`, `sunflower_disc`, `sunflower_grande_xl`,
  `sunflower_grande_soft`.
- ✓ **−234 linie martwego kodu** — cała maszyneria log-spiralna
  (`_log_quads`/`_log_mesh`/`_bridge`/`_rosette`/`_emit_polys`/`_rh_*`) była
  wyłącznie pod `rhombs_*`; `_sierp4` osierocony po `sierpinski_d`.
- ✓ **`_sun_arc` PRZYWRÓCONY** — mimo nazwy od `sunburst` jest współdzielony
  przez `scales`/`nautilus`/`voderberg`/`truchet`; usunięcie go wywaliło
  25 testów w kształtach nietkniętych.
- ✓ **Kolejność `SHAPE_MODES` → ALFABETYCZNA**; `shape_names()` = 50 nazw.
- ✓ **Dropdown kształtów w GUI w 2 kolumnach** (25+25, bez przewijania) —
  `_spread_dropdown_columns()` w `gui.py`; CTk dropdown to `tkinter.Menu`,
  który wspiera per-wpis `columnbreak`. Zweryfikowane:
  `ammann_beenker..puzzle_classic` | `puzzle_hex..weave`.
- ✓ **`kites` — ząbkowanie krawędzi NAPRAWIONE** (`5f0e5cd`): filtr zmieniony
  z „centroid w kadrze" na „bbox przecina kadr". Pomiar: **2,349% → 0,000%**
  niepokrytego kadru (pasmo dolne 12,57% → 0). Formalny test partycji: suma
  pól przyciętych = **1 080 000,0 = dokładnie pole kadru**.
- ✓ **Zlikwidowane potrojenie przebiegu siatki kites** — jeden `_kite_lattice()`
  + modułowy `_kite_poly()`; konsumują go generator, gałąź `_do_render` i
  `_grout_cells_kites`. Goldeny `kites` zregenerowane, 4 nowe testy.
- ✓ **Sweep pokrycia po wszystkich 53 kształtach polygon** — `kites` był
  JEDYNYM z wadą (reszta 0,000%, `girih` 0,011% = znana otoczka).
- ✓ **Analiza krytyczna 50 mozaik** — 7 punktów z pomiarami (szum w niebie,
  niewidoczność kształtu przy oglądaniu całości, rozjazd ziarna, wielkie
  komórki `sierpinski`, `escher_lizard`, grout, `bloom`) + rekomendacja dla
  każdego. Wszystko w MEMORY.md → Aktywne TODO [2026-07-26].
- ✓ **MEMORY.md zaktualizowane** (`75cbf8b`) + naprawiony drift komentarza w
  `test_grout_engine.py`.
- ✓ **565 testów przechodzi**; oba commity kodu zweryfikowane jako zielone
  OSOBNO (nie tylko stan końcowy).
- ✓ **Push na origin/main** — 8 commitów.

## Co zostało (backlog sesji)

- ⚠ **`output/shapes/…_kites_….jpg` NIEAKTUALNY** — plik z 22.07 22:00,
  geometria zmieniona 26.07. Wymaga ponownego renderu @8K (świadomie odłożone).
- ⟳ **README EN+PL: tabela kształtów wymienia 9 pozycji, rejestr ma 50.**
  Było w backlogu, teraz na ścieżce krytycznej przed publikacją galerii.
- ⟳ **E8 krok 3: galeria 16K** — zablokowana do czasu rozstrzygnięcia blend/tint
  (patrz NASTĘPNY KROK).
- ⟳ **Driver renderu wciąż efemeryczny** — `render_all_shapes.py` odtwarzany już
  3× ze scratchpada. Rozważyć utrwalenie jako `src/tools/render_shapes_batch.py`.
- ⟳ Rekomendacje z analizy (kolejność wg mojej oceny): sweep blend/tint →
  usunąć `bloom` → rename `escher_lizard` → kalibracja `scale` dla 4 kształtów
  jednorodnych → A/B `sierpinski` → grout=off dla kształtów o dużym udziale tuszu.
- ⟳ medium=3px / thick=5px wciąż NIEzweryfikowane na realnym renderze.
- ⟳ Hero panorama: lokalna, NIE opublikowana (Wariant C odłożony).
- ⟳ (przeniesione) PLAN_FRACTAL F1a.

## Aktywne pliki

- `src/engine_smart.py` — rejestr 50 alfabetycznie, `_kite_lattice`/`_kite_poly`,
  usunięte generatory + log-spirale, `_sun_arc` przywrócony.
- `src/gui.py` — `_spread_dropdown_columns()`, `import tkinter`.
- `tests/test_grout_engine.py` — sekcja „kites: the frame edge", helpery
  `_shoelace`/`_clip_to_frame`, `_SIERP_GENS` = 1 wpis.
- `tests/test_golden_shapes.py` — goldeny `kites` zregenerowane, 18 wpisów usuniętych.
- `src/tools/gen_e7_schemes.py`, `gen_sunflower_schemes.py`,
  `gen_extra_shape_schemes.py` — listy SPEC przycięte.
- `MEMORY.md` — 3 nowe wpisy [2026-07-26].
- `output/shapes/` — 50 mozaik 8K (gitignored); **kites nieaktualny**.
- EFEMERYCZNE (scratchpad): `coverage_sweep.py`, `quality.py`, `grain.py`,
  `kites_cover.py`, `contact.py`, `crops2.py`, `make_thumbs.py`.

## Otwarte pytania

- **Od czego zacząć następną sesję** — przedstawiłem 6 rekomendacji z priorytetem,
  user wywołał /end bez wyboru. NASTĘPNY KROK to moja rekomendacja, nie decyzja.
- **`bloom`** — rekomenduję usunięcie (nierozróżnialny od `phyllotaxis` w mozaice:
  dE 11,47 vs 11,44); user go NIE wskazał do usunięcia, więc został.
- **`escher_lizard`** — rename czy prawdziwa sylwetka? Rekomenduję rename.
- **Kalibracja `base_s`** — przed jakąkolwiek zmianą przemierzyć średnią ważoną
  polem `Σa²/Σa`, nie medianą (mediana kłamie dla kształtów bimodalnych).
- **Publikacja hero panoramy** (Wariant C) — decyzja usera, wciąż otwarta.

## Do MEMORY.md (przeniesiono)

- **Rozwiązane problemy** [2026-07-26]: ząbkowanie `kites` + META-LEKCJA
  „golden nie drgnął po celowej zmianie pikseli = dowód, że dotknięty kod NIE
  jest ścieżką produkcyjną" + odruch „grep nazwy kształtu przed zmianą
  geometrii" + formalny test partycji jako instrument.
- **Odrzucone podejścia** [2026-07-26]: lista 9 usuniętych kształtów (nie
  proponować ponownie) + pułapki usuwania (`_sun_arc`, log-spirale, `_sierp4`,
  `gen_e7_schemes`) + kolejność alfabetyczna + dropdown 2 kolumny.
- **Aktywne TODO** [2026-07-26]: analiza krytyczna 50 mozaik — 7 punktów z
  liczbami i rekomendacjami, w tym uwaga metodologiczna o `Σa²/Σa` vs mediana.
- **Architektura**: lista geometrii zastąpiona wskazaniem na `SHAPE_MODES`
  jako jedyne źródło prawdy (poprzednia 9-pozycyjna była nieaktualna).
