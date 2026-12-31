# Pod maską

[English](ENGINEERING.md) · **Polski**

Jak działają silniki, co było trudne i ile to kosztuje czasu i pamięci. Graf modułów: [ARCHITECTURE.md](ARCHITECTURE.md).

- [Najciekawsze rozwiązania techniczne](#najciekawsze-rozwiązania-techniczne)
- [Jak to działa](#jak-to-działa)
- [Architektura](#architektura)
- [Wydajność](#wydajność)
- [Struktura projektu](#struktura-projektu)
- [Historia rozwoju](#historia-rozwoju)

---

## Najciekawsze rozwiązania techniczne

Kilka części tego projektu było naprawdę nietrywialnych do zbudowania:

- **Dokładne aperiodyczne kafelkowanie spectre.** Kształtu `spectre` nie da się ułożyć na żadnej regularnej siatce, więc silnik oblicza układ systemem podstawień dziewięciu metakafelków opracowanym przez autorów kształtu (Γ Δ Θ Λ Ξ Π Σ Φ Ψ, w tym „mistyczna" para Γ), przeniesionym do Pythona ze [wzorcowego kodu Craiga S. Kaplana](https://cs.uwaterloo.ca/~csk/spectre/). To wersja o prostych krawędziach, aperiodyczna, o ile nie używa się odbić lustrzanych; testy sprawdzają, że wszystkie kafelki mają tę samą skrętność i że kadr jest w pełni pokryty. Zobacz `src/spectre_tiling.py`.
- **Maskowanie kafelków niewypukłych.** Kafelki kite i spectre są nieprostokątne; silnik renderuje każde zdjęcie w masce wielokąta i wypełnia obszar zewnętrzny wartością średnią, aby treść sąsiadów nigdy nie przeciekała przez granice kafelków.
- **Typografia dopasowana gęstością w ponad 50 blokach Unicode.** Indekser typo renderuje każdy obsługiwany glif, mierzy jego gęstość tuszu i pomija niezdefiniowane punkty kodowe przez `cmap` fontu, dzięki czemu w wyniku nie pojawiają się puste pola ".notdef" — co czyni czytelnymi nawet mozaiki złożone wyłącznie z hieroglifów czy klinopisu.
- **Bezpieczny współbieżnie podgląd.** Schemat tokenu generacji plus podwójnie sprawdzany zamek (double-checked lock) na cache sąsiedztwa utrzymują renderowanie podglądu w tle wolne od wyścigów.

---

## Jak to działa

### Silnik Smart — dopasowanie kolorów

Każdy kafelek to **79-wymiarowy wektor cech**: siatka 5×5 komórek nałożona na tę część zdjęcia, którą pokaże kafelek (indeks przechowuje siatki dla siedmiu proporcji kafelka, od 1:3 do 3:1), opisanych średnimi wartościami LAB (L\*, a\*, b\*) (75 wymiarów) plus cztery cechy luminancji krawędzi. Ujmuje to dominujący kolor, przestrzenny gradient barw i lokalną strukturę krawędzi. Podczas renderu odległości każdego sektora od **wszystkich** kafelków są liczone jako mnożenie macierzy w float32, a kilkaset najbliższych trafia do etapu antypowtórzeń; działa to sprawnie także przy 400 000+ kafelkach. (`cKDTree` też jest w użyciu, ale tylko do ustalenia, które kafelki sąsiadują.) Indeks jest **zawsze** budowany w 79 wymiarach; flaga `--edge-aware` przełącza jedynie to, czy cztery cechy krawędzi są *używane* podczas dopasowania (wzajemnie wykluczająca się z odbiciem) — nie zmienia sposobu budowy indeksu.

### Silnik Typo — dopasowanie jasności

Każdy glif jest wstępnie zrenderowany, a jego **znormalizowana gęstość tuszu** (udział ciemnych pikseli) zapisana. Podczas renderu silnik mapuje średnią jasność każdej komórki na najbliższy glif według gęstości, losuje jeden z małego okna wokół tej gęstości dla urozmaicenia i rysuje go w wybranym trybie stylu.

### Antypowtórzenia (silnik Smart)

- **Ograniczenie sąsiedztwa:** dla każdego kafelka silnik zbiera kafelki już umieszczone w promieniu ~3,5× rozmiaru kafelka (1,5× dla bibliotek poniżej 5000 zdjęć, w których zabrakłoby dobrze dopasowanych kolorów) i dodaje bardzo dużą karę (faktycznie zakazując) ponownemu użyciu tego samego *pliku źródłowego* wśród nich.
- **Kara częstotliwościowa:** każde użycie pliku źródłowego zwiększa licznik, a wynik staje się `distance + kara`, gdzie `kara` rośnie wraz z `used_count² × freq_penalty × 0.001` (`freq_penalty = 30.0` domyślnie) — kwadratowa, samobalansująca się presja ku różnorodności.
- **Pasmo wierności koloru:** kara jest ograniczona. Nieograniczona przerasta w końcu dowolną różnicę koloru i w płaskim obszarze, takim jak niebo, spycha wybór poza wszystkie kafelki, które naprawdę pasują, aż do ciemnych i źle dopasowanych. Każdy sektor dostaje więc budżet `freq_tolerance_de` w jednostkach CIELAB ΔE (2,0 domyślnie) wokół swojego najlepszego dostępnego dopasowania: kara może przestawiać kandydatów wewnątrz pasma, ale nigdy nie wypromuje kandydata spoza niego. Zmierzone na renderze 8K: ciemne piksele w płaskim niebie spadają z 6,5% do 1,3%, a odchylenie standardowe nieba maleje o połowę.
- Obie reguły traktują wszystkie odbite warianty obrazu jako jedną tożsamość źródłową.

---

## Architektura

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

Pełny graf zależności modułów: [docs/ARCHITECTURE.md](ARCHITECTURE.md).

---

## Wydajność

Zmierzone na: **i5-12500H · 32 GB DDR4** (silniki działają na CPU; GPU nie jest używane). Biblioteka ok. 455 000 zdjęć, grudzień 2026. Odtworzysz przez `python -m tests.benchmark`.

<!-- BENCHMARK:START -->
| Operacja | Czas |
|---|---|
| Indeks 10 000 kafelków | 16 s |
| Indeks 50 000 kafelków | 1,4 min |
| Render 4K · kafelki kwadratowe | 8,9 s |
| Render 8K · kafelki heksagonalne | 37 s |
| Render 16K · kafelki `kites` | 4,7 min |
| Symbol mosaic 8K · czarne na białym | 22 s |
<!-- BENCHMARK:END -->

> Pojedyncza kolumna „Czas" jest celowa — oba silniki działają na CPU, więc nie ma osobnej ścieżki GPU. 16K z kształtem niewypukłym (kite/spectre) to ciężki skrajny przypadek; kształty prostokątne i niższe rozdzielczości są znacznie szybsze.
>
> **Pamięć:** szczytowe zużycie RAM skaluje się z rozdzielczością wyjściową. Render 8K osiąga szczyt 0,7 GB przy 5000 zdjęć i 2,7 GB przy 422 tys.; render 16K trzyma całe płótno w pamięci i osiąga szczyt rzędu ~4 GB (kształty niewypukłe są najcięższe). Wcześniejsze wersje sięgały ~10 GB przy 16K; ścieżka dopasowania w float32 i leniwe maski kafelków zmniejszyły to mniej więcej o połowę.

### Inżynieria wydajności — zejście z ~10 GB do ~4 GB przy 16K

Ścieżka 16K początkowo osiągała szczyt ~10 GB RAM i zajmowała ~21 minut na render. Profilowanie sprowadziło to do **3,9 GB i 5,9 minuty — bez zmiany ani jednego piksela wyjścia.** (Liczby z tamtego czasu; aktualne są w tabeli wyżej.) To zwięzłe studium przypadku w duchu *zmierz → przypisz → napraw pod inwariantem*:

**1 · Uczyń szczyt mierzalnym.** Benchmark próbkował RSS tylko przed i po renderze, więc prawdziwy skok — chwilowy, znikający w milisekundach — nigdy się nie pojawiał. Wątek samplujący co 50 ms (`PeakRAMSampler`, `tests/benchmark.py`) rejestruje teraz rzeczywisty szczyt całego przebiegu.

**2 · Przypisz skok.** To nie było płótno (bufor RGBA 16K to tylko ~0,5 GB i jest rezydentny, nie chwilowy). Winowajcą było dopasowanie kafelków: `cdist` ze SciPy liczył w **float64** po całej bibliotece 454 857 kafelków przy każdym chunku — macierz odległości `cel × biblioteka`, która podwojona dla kafelków lustrzanych chwilowo alokowała ~3,6 GB i ciągnęła sumę ku ~10 GB.

**3 · Zastąp pod inwariantem numerycznym.** `_euclid_f32` (`src/engine_smart.py`) liczy identyczną odległość euklidesową przez tożsamość GEMM `‖a‖² + ‖b‖² − 2·a·b` w **float32**, z adaptacyjnym rozmiarem chunku ograniczającym każdą macierz do ~256 MB. *Inwariant:* musi zwracać **prawdziwą** odległość euklidesową (końcowy `sqrt`) — wynik to `odległość + kara_częstotliwości`, addytywna mieszanka, którą kwadraty odległości po cichu by rozregulowały. Parytet vs `cdist` zweryfikowany w testach: maks. błąd `4,6e-6`, identyczne top-k, identyczny zwycięzca per kafelek.

**4 · Odrocz alokację pod inwariantem bit-w-bit.** Kształty niewypukłe (kite/spectre) materializowały wcześniej maskę PIL per sektor z góry. `_LazyMask` przechowuje wielokąt i rasteryzuje dopiero przy kompozycie. *Inwariant:* render musi być **bit-w-bit identyczny** (kite natywnie `aa=1`, spectre supersampling `aa=4` + LANCZOS) — pilnowane przez złote testy SHA-256 w CI.

| 16K · kite | Przed | Po |
|---|---|---|
| Szczyt RAM (cały przebieg) | ~10 GB | **3,9 GB** |
| Czas renderu | ~21 min | **5,9 min** |

Przyspieszenie przyszło za darmo: float32 GEMM wyparł float64 `cdist`, więc dopasowanie stało się i lżejsze, i szybsze. Świadomym nie-celem był render płótna we fragmentach — atakuje *najmniejszy* składnik (płótno), łamiąc kontrakt `_do_render → PIL`, na którym opierają się podgląd i GUI, więc opłaca się dopiero powyżej 16K.

---

## Struktura projektu

```
Neural-Mosaic/
├── src/
│   ├── gui.py              # Entry point — aplikacja CustomTkinter (3 zakładki)
│   ├── engine_smart.py     # Silnik fotomozaiki z dopasowaniem koloru (LAB)
│   ├── engine_typo.py      # Silnik mozaiki typograficznej / glifowej
│   ├── shape_groups.py     # Grupy i supergrupy kafelków: układy dla każdego kształtu
│   ├── spectre_tiling.py   # System podstawień aperiodycznego monokafelka spectre
│   ├── preview.py          # PreviewRenderer — render w tle z debounce 300 ms
│   ├── cli.py              # Bezgłowe CLI: podkomendy render, batch i dzi
│   ├── indexer_smart.py    # Buduje data/smart_index.pkl
│   ├── indexer_typo.py     # Buduje data/typo_index.pkl
│   ├── font_groups.py      # Definicje grup fontów dla silnika typo
│   ├── library_dirs.py     # Jedno źródło prawdy dla ścieżek biblioteki kafelków
│   ├── i18n.py             # Języki programu (słowniki w assets/lang/)
│   ├── app_paths.py        # Folder danych użytkownika (z kodu, po instalacji, wersja przenośna)
│   ├── photo_packs.py      # Gotowe pakiety zdjęć z COCO
│   ├── downloader_v2.py    # Uprzejmy downloader CC0/PD (muzea, NASA, Openverse, Wikimedia)
│   ├── optimizer.py        # Normalizacja i czyszczenie obrazów
│   ├── ai_core.py          # Model głębi MiDaS (zachowany pod przyszłe funkcje depth-aware)
│   └── config.py           # Dataclass ustawień (czyta .env)
├── assets/
│   ├── fonts/              # Dołączone fonty .ttf / .otf (+ licenses/)
│   ├── lang/               # Tłumaczenia programu, jeden JSON na język
│   ├── packs/              # Listy zdjęć w pakietach
│   └── examples/           # Obrazy do galerii
├── data/
│   ├── library_*/tiles/    # Biblioteki kafelków: packs, starter, public, public_2, extended, private (zob. src/library_dirs.py)
│   ├── tiles/              # Legacy: katalog docelowy downloadera
│   └── .thumbs/            # Cache miniatur (runtime, poza repo)
├── tests/
├── .env.example
├── CONTRIBUTING.md
├── Makefile
└── requirements.txt
```

---

## Historia rozwoju

Neural-Mosaic przeszedł przez kilka podejść, zanim ustaliła się obecna architektura:

- **v1–v2:** Dopasowanie semantyczne z OpenAI CLIP (ViT-B/32) — świadome percepcyjnie, ale niewierne kolorystycznie.
- **v3–v4:** Hybrydowe punktowanie CLIP + RGB z analizą strukturalną VGG-19 i transformacjami kafelków (odbicia, rotacje).
- **v5 (obecna):** Zastąpienie uczonych osadzeń bezpośrednim dopasowaniem koloru LAB. Usunęło to wąskie gardło pamięci GPU dużych modeli neuronowych, dając jednocześnie ostrzejszą wierność barw; siatka LAB 5×5 zachowuje świadomość struktury przestrzennej, która motywowała podejście VGG.

Każda iteracja zachowała logikę antypowtórzeniową i wielokształtną geometrię kafelków — najbardziej wyróżniające się części silnika.
