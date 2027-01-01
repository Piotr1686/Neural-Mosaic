# Przewodnik

[English](GUIDE.md) · **Polski**

Wszystko, co potrafi Neural-Mosaic, krok po kroku. Jesteś tu pierwszy raz? Zacznij od [README](../README.pl.md). Opisy podają angielskie nazwy przycisków.

- [Funkcje](#funkcje)
- [Budowanie biblioteki kafelków](#budowanie-biblioteki-kafelków)
- [Praca w GUI](#praca-w-gui)
- [Użycie CLI](#użycie-cli)
- [Konfiguracja](#konfiguracja)
- [Przewodnik rozmiarów wydruku](#przewodnik-rozmiarów-wydruku)
- [Zastosowania](#zastosowania)
- [Wymagania](#wymagania)
- [Rozwiązywanie problemów](#rozwiązywanie-problemów)
- [Znane ograniczenia](#znane-ograniczenia)

---

## Funkcje

Neural-Mosaic to samodzielne narzędzie desktopowe z dwoma niezależnymi silnikami kreatywnymi, dostępnymi z jednego GUI w ciemnym motywie oraz z bezgłowego CLI. Wczytaj obraz, skonfiguruj kilka opcji i kliknij **Render** — praca biegnie w wątku w tle, a interfejs pozostaje responsywny.

### Smart Photo Mosaic

Odtwarza obraz docelowy, kafelkując go zdjęciami z Twojej biblioteki. Dopasowanie odbywa się w **przestrzeni barw CIE-LAB** przy użyciu siatki regionalnej 5×5 na kafelek (75 wymiarów), co zachowuje zarówno ogólny odcień, jak i lokalne przejścia kolorów. Każdy sektor jest porównywany z każdym kafelkiem biblioteki, w jednym dużym mnożeniu macierzy na CPU, więc najlepsze dopasowanie nigdy nie umyka.

| Kontrolka | Opcje |
|---|---|
| Rozdzielczość wyjściowa | 2K · 4K · 8K · **16K** |
| Zdjęcia w mozaice | Wszystkie · tylko moje · tylko pobrane — zobacz [Budowanie biblioteki kafelków](#budowanie-biblioteki-kafelków) |
| Mnożnik rozmiaru kafelka | 0.5 · 0.75 · 1.0 · 1.75 · 2.0 |
| Kształt kafelka | **47 kafelkowań** — zobacz [pełną listę](#kształty-kafelków) poniżej |
| Zezwól na odbicia (Mirroring) | W locie odbija kafelki w poziomie, podwajając efektywną bibliotekę bez dodatkowego miejsca na dysku |
| Ramki kafelków (Tile Borders) | Brak · równa przerwa · linie fugi (`thin` / `medium` / `thick`) w 12 stylach i kilku kolorach |
| Poziom obrysu | Każdy kafelek · Grupy · Supergrupy — zobacz [Grupy kafelków](#grupy-kafelków) |
| Color Blend | 0%–40% — miesza oryginalne zdjęcie na mozaikę, łagodząc przejścia |
| Tile Tint | 0%–40% — przesuwa każdy kafelek ku średniej barwie docelowego sektora dla większej wierności koloru |

Kształt **`kites`** dzieli każdy spłaszczony heksagon na 6 latawców i renderuje każdy latawiec jako osobne zdjęcie (siatka deltoidalna trójheksagonalna). Kształt **`spectre`** kafelkuje obraz aperiodycznym monokafelkiem z 2023 roku, zawsze o tej samej skrętności — zobacz [Najciekawsze rozwiązania techniczne](ENGINEERING.pl.md#najciekawsze-rozwiązania-techniczne).

#### Kształty kafelków

Wszystkie **47 kafelkowań** dzieli kadr dokładnie — bez dziur i bez nakładek — a każde jest przypięte złotymi testami co do piksela. Jedynym źródłem prawdy jest `SHAPE_MODES` w `src/engine_smart.py`; listę wypiszesz w locie: `python -c "from src.engine_smart import shape_names; print(shape_names())"`.

| Rodzina | Kształty |
|---|---|
| **Kraty** (12) | `square` · `rectangle_3x1` · `brick_wall` · `hexagon` · `hexagon_romb` · `romb` · `triangle` · `stagger_tri` · `scales` · `braid` · `weave` · `moire` |
| **Klasyczne teselacje** (15) | `cairo` · `floret` · `pinwheel` · `trunc_hex` · `trunc_square` · `rhombitrihex` · `pythagorean` · `kites` · `truchet` · `truchet_hex` · `voderberg` · `escher_hex` · `puzzle_classic` · `puzzle_hex` · `puzzle_ribbon` |
| **Aperiodyczne / kwazikryształy** (6) | `spectre` · `penrose` · `penrose_p2` · `ammann_beenker` · `girih` · `gereh` |
| **Fraktalne** (6) | `sierpinski` · `koch_island` · `koch_snowflake` · `dragon` · `gosper` · `rosette_fractal` |
| **Promieniste i organiczne** (8) | `voronoi` · `pebbles` · `phyllotaxis` · `nautilus` · `rosette` · `poincare` · `sunflower_grande` · `sunflower_grande_inverse` |

#### Grupy kafelków

Fuga nie musi obrysowywać każdego kafelka. W **każdym z 47 kształtów** kafelki można zebrać w **grupy** i **supergrupy**, a fugą obrysować tylko je: kwiaty z siedmiu w `hexagon`, superkafle w `spectre`, ramiona spirali w słonecznikach.

- **Układy.** Każdy kształt ma trzy sposoby grupowania kafelków; `square`, `triangle`, `hexagon`, `kites`, `poincare` i `penrose` zachowują też układ klasyczny. GUI pokazuje je jako klikalne miniatury i pamięta wybór osobno dla każdego kształtu.
- **Podgląd.** Schemat kształtu oddala się wraz z rozmiarem kafelka, dzięki czemu widać całe supergrupy. **Colour groups** koloruje grupy zamiast pojedynczych kafelków, a do wyboru jest pięć palet.
- **Język.** Polski, angielski, niemiecki i hiszpański, zmieniane w działającym programie (*Wygląd i język…*).
- **Tło.** *Wygląd i język…* (*Appearance & Language…*) daje pięć motywów okna ze wzorem z kafelków spectre.

**System antypowtórzeniowy.** To samo zdjęcie nie pojawia się dwa razy w promieniu kilku kafelków, a kara rosnąca z każdym użyciem faworyzuje zdjęcia jeszcze nieużyte. Razem pilnują, by pojedyncze zdjęcia nie zdominowały kompozycji (szczegóły w [Jak to działa](ENGINEERING.pl.md#jak-to-działa)).

### Symbol Mosaic (Typo)

Odtwarza obraz docelowy przy użyciu glifów typograficznych zamiast zdjęć. Każda komórka zostaje zastąpiona znakiem, którego **znormalizowana gęstość tuszu** najlepiej odpowiada lokalnej jasności. Zestaw glifów obejmuje **siedem grup fontów** i szeroki zakres pism Unicode.

| Kontrolka | Opcje |
|---|---|
| Rozdzielczość wyjściowa | 4K · 8K · **16K** (CLI przyjmuje też 2K) |
| Mnożnik rozmiaru symbolu | 0.5 · 0.75 · 1.0 · 1.75 · 2.0 |
| Tryb stylu | `black_on_white` · `white_on_black` |
| Grupy fontów | CJK · Starożytne · Symbole · Latin · Dekoracyjne · Odręczne · Inne |

Skanowanie fontów to jedno kliknięcie w GUI (lub `python -m src.indexer_typo`). Wszystkie dołączone fonty znajdują się w `assets/fonts/` na licencji SIL Open Font License 1.1 lub Apache License 2.0 (teksty w `assets/fonts/licenses/`).

| Grupa | Kod `--font-groups` | Pisma / fonty |
|---|---|---|
| **CJK** | `A_cjk` | Noto Sans/Serif JP·SC·KR·TC, Sawarabi Mincho, M PLUS — Hanzi, Kana, Hangul |
| **Starożytne i egzotyczne** | `B_ancient` | Hieroglify egipskie i anatolijskie, klinopis, Linear A/B, fenickie, runiczne, ogham, … |
| **Symbole i geometryczne** | `C_symbols` | Noto Math, Music, Emoji, Symbols, Yarndings |
| **Latin Clean** | `D_latin_clean` | Noto Sans, IBM Plex Mono, JetBrains Mono, Inconsolata, Space Mono |
| **Dekoracyjne / display** | `E_decorative` | Creepster, Monoton, Matemasie, Bitcount, Danfo, Splash |
| **Odręczne / pismo ozdobne** | `F_handwriting` | Dancing Script, Sacramento, Tangerine, Allura, Pinyon |
| **Inne** | `G_uncategorized` | Arabski, bengalski, syngaleski |
| **Własne fonty** | `H_own` | Fonty dodane przez Ciebie |

Grupy CJK, starożytne, symbole i inne używają tylko własnych znaków: zwykłe litery łacińskie i cyfry, które te fonty też zawierają, są pomijane.

### Przeglądarka biblioteki kafelków

Zakładka **Tile Library** pozwala przejrzeć, filtrować i kuratorsko zarządzać kolekcją przed renderem.

| Funkcja | Szczegóły |
|---|---|
| Siatka miniatur | Leniwie ładowane podglądy 120 px, paginowane (200 na stronę, „Load More"), cache'owane przy pierwszym wczytaniu |
| Filtry | **Jasność** (Dark / Mid / Bright), **Tekstura** (Flat / Textured), fragment **nazwy pliku** |
| Sortowanie | Nazwa A–Z / Z–A, Najnowsze, Najstarsze |
| Mapa pokrycia LAB | Wyskakujące okno matplotlib: pokrycie gamy a\*–b\* (hex-bin) + wykres różnorodności PCA dla całego indeksu |
| Wybór kafelków | Kliknij kafelek, aby go zaznaczyć (podświetlenie w kolorze motywu); kliknij ponownie, aby odznaczyć |
| Eksport złych kafelków | Zapisuje wybrane nazwy plików do `data/library_*/excluded.txt` — idempotentnie, bezpiecznie uruchamiać ponownie |

`excluded.txt` jest odczytywany przy przyszłych przebudowach indeksu, aby pominąć znane złe kafelki bez usuwania oryginałów.

### Ręczny podgląd

Zarówno zakładka **Smart Photo Mosaic**, jak i **Symbol Mosaic** mają panel podglądu po prawej. Zdjęcie jest renderowane tylko **na żądanie**, po kliknięciu **Generate Preview**; zmiana opcji nigdy sama nie uruchamia renderu. Od razu pojawia się tylko to, co nie wymaga dopasowywania: wybór kształtu rysuje schemat kafelkowania z bieżącymi ramkami, a zaznaczenie grupy fontów pokazuje losowe znaki z niej.

- Trzy rozmiary podglądu: ¼, ½ (domyślny) i Full — 450, 900 i 1800 px na krótszym boku; render w pełnej rozdzielczości nie jest tym objęty
- Ramki można zmieniać na gotowym podglądzie bez ponownego dopasowywania zdjęć
- Szybkie zmiany są debounce'owane (300 ms), więc rysowana jest tylko ostatnia

---

## Budowanie biblioteki kafelków

Mozaika jest tak dobra jak jej zdjęcia: na początek wystarczy kilka tysięcy różnorodnych.

**Pakiety zdjęć (zalecane).** Kliknij **Pakiet zdjęć** (**Photo Pack**) w panelu bocznym albo:

```bash
python -m src.photo_packs 5000               # albo 20000
python -m src.photo_packs 5000 --free-only   # tylko licencje pozwalające na użytek komercyjny
```

Pakiety to listy zdjęć z publicznego zbioru [COCO](https://cocodataset.org/), dobranych tak, by ich kolory odpowiadały temu, co naprawdę występuje na zdjęciach; pliki pobierają się z serwera COCO (ok. 0,75 GB dla 5000 zdjęć, 3 GB dla 20 000) do `data/library_packs/`. Zdjęcia, które już masz, są pomijane, a GUI na końcu tworzy indeks. Jeśli jakiegoś zdjęcia nie ma już na serwerze, program bierze w zamian inne o podobnych kolorach: każde zdjęcie z listy ma dwóch takich zastępców.

> **Licencje.** Domyślnie ok. 60% zdjęć w pakiecie ma *niekomercyjne* licencje Creative Commons: nadają się do prywatnych wydruków, ale nie do niczego na sprzedaż ani do reklamy. **Tylko wolne licencje** (`--free-only`) je pomija. Plik `data/library_packs/LICENCES.csv` podaje licencję i stronę autora każdego zdjęcia.

**Własne zdjęcia.** Kliknij **Dodaj własne zdjęcia…** (**Import Your Photos…**), by wskazać pojedyncze pliki, albo **Dodaj cały folder zdjęć…** (**Import a Whole Folder…**), by wziąć folder ze wszystkimi podfolderami, a potem utwórz indeks (**Update / Create Index**). Program zapisuje kopie w `data/library_private/tiles/`: obrócone jak trzeba, najwyżej 640 px na krótszym boku, bez miejsca i daty zapisanych w oryginale. Oryginałów nigdy nie zmienia, a zdjęcia, które już tam jest, nie dodaje drugi raz. Pliki wrzucone do tego folderu ręcznie też działają, ale zachowują pełny rozmiar. Plików HEIC z iPhone'a program nie odczyta; najpierw zapisz je jako JPEG.

**Których zdjęć użyć.** **Zdjęcia w mozaice** (**Photos in the Mosaic**, `--photos`) ogranicza mozaikę do **Tylko moje zdjęcia** (folder powyżej) albo **Tylko pobrane zdjęcia** (cała reszta). Jeden indeks obejmuje wszystkie, więc zmiana nie wymaga nowego indeksu.

**Sztuka z muzeów.** Uprzejmy downloader obrazów CC0 i z domeny publicznej z Openverse, Metropolitan Museum, Art Institute of Chicago, NASA, Cleveland Museum of Art i Wikimedia Commons, w rozmiarach `starter` / `public` / `extended`. Tylko z wiersza poleceń. Klucz Openverse (opcjonalny, podnosi limity) trafia do `.env`.

```bash
python -m src.downloader_v2 starter
```

Zmniejszenie za dużych zdjęć i usunięcie uszkodzonych (**nadpisuje** pliki w bibliotece): `python -m src.optimizer`.

---

## Praca w GUI

### Smart Photo Mosaic

1. **Sidebar → „Update / Create Index"** — skanuje wszystkie skonfigurowane katalogi biblioteki kafelków (`data/library_*/tiles/` oraz legacy `data/tiles/`, zdefiniowane w `src/library_dirs.py`) i buduje `data/smart_index.pkl`. Uruchom raz po dodaniu zdjęć; kolejne wczytania trwają sekundy.
2. **Sidebar → „Load Smart Index"** — wczytuje wcześniej zbudowany indeks do pamięci.
3. **Zakładka: Smart Photo Mosaic** — wybierz obraz wejściowy, rozdzielczość, kształt kafelka i opcje. Kliknij **Generate Preview**, aby zobaczyć szybki podgląd.
4. **Sidebar → „Set Output Folder"** + opcjonalnie **Project Name**.
5. Kliknij **RENDER SMART MOSAIC**. Postęp jest logowany na żywo w konsoli sidebara. Plik zapisuje się jako `<ProjectName>_Smart_<timestamp>.jpg`.

### Symbol Mosaic (Typo)

1. **Zakładka: Symbol Mosaic → „Update / Create Font Index"** — indeksuje wszystkie dołączone fonty i Twoje własne. **„Add Your Fonts..."** kopiuje pliki `.ttf`/`.otf` do `data/fonts/` i od razu je indeksuje.
2. **„Load Typo Index (Fast)"** — wczytuje indeks fontów, a za pierwszym razem go tworzy (ok. 10 sekund); etykieta statusu pokazuje, ile symboli jest gotowych.
3. Wybierz obraz wejściowy, rozdzielczość, rozmiar symbolu, grupy fontów i tryb stylu. Na starcie żadna grupa nie jest zaznaczona; po zaznaczeniu widać losowe znaki z jej fontów. Kliknij **Generate Preview**, aby zobaczyć podgląd.
4. Kliknij **RENDER SYMBOL MOSAIC**. Plik zapisuje się jako `<ProjectName>_Symbol_<timestamp>.png`.

### Mozaika do przybliżania (DZI)

1. **Zakładka: Smart Photo Mosaic → „Export Deep Zoom (DZI)..."** (po polsku **Eksport do przybliżania w przeglądarce (DZI)...**) — wybierz gotową mozaikę (także z symboli) i folder.
2. W folderze pojawią się trzy rzeczy: `<nazwa>.html`, czyli strona do otwarcia; `<nazwa>_files/`, czyli obraz w kawałkach; oraz `<nazwa>.dzi`, opis dla innych przeglądarek Deep Zoom, którego sama strona nie potrzebuje.
3. Kliknij dwukrotnie `<nazwa>.html`. Przeglądarka obrazu jest w środku strony, więc działa bez internetu. Nie zmieniaj nazwy folderu `_files` i nie przenoś go osobno.

**Publikacja w internecie.** Wgraj razem plik `.html` i folder `_files`. Za darmo zrobisz to w [GitHub Pages](https://pages.github.com/): utwórz publiczne repozytorium, wgraj oba i włącz Pages w jego ustawieniach. Adres kończy się nazwą Twojego pliku `.html`. Obraz zobaczy każdy, kto zna adres, więc najpierw zapytaj o zgodę osoby, które na nim są.

**Rozmiar.** Mozaika 16K zamienia się w kilka tysięcy małych plików, w zmierzonym przykładzie ok. 55 MB. Ponowny eksport do tego samego folderu pomija gotowe kawałki; jeśli mozaika się zmieniła, a nazwa nie, wybierz pusty folder.

### Tile Library

1. **Zakładka: Tile Library → Refresh** — skanuje wszystkie katalogi biblioteki i leniwie ładuje miniatury (paginowane; cache w `data/.thumbs/`).
2. Filtruj wg **Jasności**, **Tekstury** lub fragmentu nazwy pliku. Licznik pokazuje liczbę dopasowań z całości.
3. Kliknij **LAB Coverage Map**, aby otworzyć okno gamy kolorów + różnorodności PCA.
4. Klikaj kafelki, aby je **zaznaczyć** (podświetlenie w kolorze motywu). Po zaznaczeniu co najmniej jednego, **Export Bad Tiles...** staje się aktywny i dopisuje je do `data/library_*/excluded.txt` (idempotentnie).

---

## Użycie CLI

Do renderowania bezgłowego, skryptowych potoków lub zadań wsadowych Neural-Mosaic dostarcza CLI w `src/cli.py`. Oba silniki i wszystkie opcje są udostępnione; wymagania wstępne (zbudowany indeks oraz biblioteka kafelków/fontów) są takie same jak w GUI.

### `render` — pojedynczy obraz

```bash
# Smart photo mosaic w 8K, domyślne kafelki kwadratowe
python -m src.cli render input/portrait.jpg --engine smart --res 8K

# Smart mosaic w 16K z heksagonami, łagodnym blendem, wyłączonym odbiciem
python -m src.cli render input/portrait.jpg --engine smart --res 16K \
  --shape hexagon --blend 0.2 --tint 0.15 --no-mirror

# Obrysuj grupy heksagonów (układ 2 = kwiaty z 7) zamiast pojedynczych kafelków
python -m src.cli render input/portrait.jpg --engine smart --res 8K \
  --shape hexagon --grout medium --grout-level 2 --grout-layout 2

# Symbol mosaic w 8K, białe na czarnym, ograniczone do fontów CJK + Symbol
python -m src.cli render input/portrait.jpg --engine typo --res 8K \
  --mode white_on_black --font-groups A_cjk C_symbols
```

Wyjście domyślnie trafia do `output/<stem>_<engine>_<res>_<timestamp>.{jpg|png}`. Nadpiszesz to przez `--output PATH`.

### `batch` — cały folder, idempotentnie

```bash
# Wyrenderuj każdy *.jpg z ./input/ do ./output/ w 4K
python -m src.cli batch ./input ./output --engine smart --res 4K

# Własny wzorzec glob
python -m src.cli batch ./input ./output --engine smart --res 8K --pattern '*.png'
```

Nazwy wyjścia batcha są **bez znacznika czasu** — `{stem}_{engine}_{res}_{shape|mode}.ext` — więc ponowne uruchomienie tej samej komendy pomija już wyrenderowane pliki. Nieudane rendery są logowane, a uruchomienie kończy się kodem `1`.

### `dzi` — wersja do przybliżania w przeglądarce

```bash
# Zamień gotową mozaikę w stronę internetową z piramidą Deep Zoom
python -m src.cli dzi output/mosaic.jpg ./moja_strona/tiles
```

### Najczęstsze opcje

| Opcja | Silnik | Domyślnie | Uwagi |
|---|---|---|---|
| `--engine {smart,typo}` | oba | wymagane | Którego renderera użyć |
| `--res {2K,4K,8K,16K}` | oba | `8K` | Rozdzielczość wyjściowa |
| `--index PATH` | oba | `data/<engine>_index.pkl` | Nadpisanie lokalizacji indeksu |
| `--shape SHAPE` | smart | `square` | Dowolne z [47 kafelkowań](#kształty-kafelków) |
| `--photos {all,own,downloaded}` | smart | `all` | Wszystkie zdjęcia, tylko własne albo tylko pobrane |
| `--scale FLOAT` | oba | `1.0` | Mnożnik rozmiaru kafelka/glifu (0.5–2.0) |
| `--blend FLOAT` | smart | `0.0` | Blend oryginału na mozaikę, 0.0–0.4 |
| `--tint FLOAT` | smart | `0.0` | Barwienie kafelka ku kolorowi sektora, 0.0–0.4 |
| `--border` | smart | wyłączone | Zostaw równą ciemną przerwę między kafelkami |
| `--grout {thin,medium,thick}` | smart | wyłączone | Rysuj linie fugi między kafelkami |
| `--grout-level {1,2,3}` | smart | `1` | Obrysuj każdy kafelek, [grupy](#grupy-kafelków) albo same supergrupy |
| `--grout-layout {0,1,2,3}` | smart | zależnie od kształtu | Układ grup dla poziomu 2 i 3 (`0` = klasyczny, tylko sześć kształtów) |
| `--grout-style STYLE` | smart | `solid` | Styl linii fugi |
| `--grout-color COLOR` | smart | `black` | Kolor fugi |
| `--no-mirror` | smart | odbicie wł. | Wyłącz poziome odbijanie kafelków |
| `--edge-aware` | smart | wyłączone | Użyj 4 cech luminancji krawędzi przy dopasowaniu (indeks zawsze 79-wym.; wzajemnie wyklucza się z odbiciem) |
| `--save-used-tiles` | smart | wyłączone | Zapisz też listę użytych zdjęć jako JSON |
| `--mode {black_on_white,white_on_black}` | typo | `black_on_white` | Tryb renderu symboli |
| `--font-groups GROUP ...` | typo | wszystkie | Podzbiór: `A_cjk` · `B_ancient` · `C_symbols` · `D_latin_clean` · `E_decorative` · `F_handwriting` · `G_uncategorized` |
| `--variation INT` | typo | `20` | Okno gęstości glifów |
| `--verbose` | oba | wyłączone | Logowanie na poziomie debug |

Logi trafiają do `logs/cli.log` oraz na stdout. Uruchom `python -m src.cli --help` (lub `render --help` / `batch --help`), aby zobaczyć pełną referencję.

---

## Konfiguracja

Opcjonalne: czytają je tylko downloadery i optymalizator. Skopiuj `.env.example` do `.env` i dostosuj:

```bash
cp .env.example .env
```

| Zmienna | Domyślnie | Opis |
|---|---|---|
| `NUM_TILES` | `300000` | Ile zdjęć pobiera starszy `src.fast_downloader`; to nie limit dla indeksera ani silnika |
| `DOWNLOAD_SIZE` | `512` | Rozdzielczość, w której starszy `src.downloader` pobiera zdjęcia. Istniejące biblioteki 250 px: odzyskaj pełny rozmiar przez `python -m src.tools.upgrade_tiles` (COCO) do nakładki `data/tiles_hires` |
| `OPTIMIZER_SHORT_SIDE` | `512` | Największy krótszy bok, do którego optymalizator zmniejsza zdjęcia, **nadpisując pliki** |
| `OPENVERSE_CLIENT_ID` / `_SECRET` | puste | Opcjonalne dane logowania do API Openverse dla `downloader_v2` |

---

## Przewodnik rozmiarów wydruku

Maksymalne zalecane wymiary wydruku dla każdej rozdzielczości, przy dwóch typowych ustawieniach DPI (wymiary pikselowe silnika Smart).

| Rozdzielczość | Piksele | @ 300 DPI (jakość foto) | @ 150 DPI (duży format) | Najlepsze do |
|---|---|---|---|---|
| **16K** | 15360 × 8640 | 130 × 73 cm | 260 × 146 cm | Billboard, duże płótno, plakat A0+ |
| **8K** | 7680 × 4320 | 65 × 37 cm | 130 × 73 cm | Plakat A1, średnie płótno |
| **4K** | 3840 × 2160 | 33 × 18 cm | 65 × 37 cm | Wydruk A3 w ramce |
| **2K** | 1920 × 1080 | 16 × 9 cm | 33 × 18 cm | Wkładka A5, wyświetlacz cyfrowy |

> Orientacje pionowe zamieniają szerokość z wysokością. Wymiary dotyczą obrazu 16:9; przy innych proporcjach silnik Smart zachowuje dłuższy bok. Silnik Symbol tworzy obraz o szerokości 4500 / 9000 / 16 000 px w 4K / 8K / 16K.

---

## Zastosowania

Neural-Mosaic jest zbudowany pod projekty, które potrzebują jednocześnie fotograficznego detalu *i* skali wydruku fizycznego.

### Spersonalizowane wydruki pamiątkowe — śluby, rocznice, „pierwszy rok"

Zamień portret w mozaikę 16K złożoną z 2000–5000 **własnych** zdjęć danej osoby — archiwa z telefonu, eksporty z social mediów, albumy rodzinne. Wydrukowany w formacie 100×150 cm na płótnie, portret czyta się z drugiego końca pokoju, a z bliska każdy kafelek to prawdziwe wspomnienie.

> **Dlaczego to działa:** silnik antypowtórzeniowy pilnuje, by pojedyncze zdjęcia nie dominowały, a kształt `kites` nadaje wydrukowi galeryjną, nieprostokątną geometrię.

### Wizualizacje marki i kampanii — obrazy hero z bibliotek produktowych lub UGC

Zbuduj kampanijny obraz hero — logo, portret ambasadora, kluczowy symbol — z katalogu produktów lub treści tworzonych przez użytkowników. Eksportuj w 16K na billboardy i okładki raportów; ten sam render zmniejsz do 4K na reels i web. Jeden render → każdy kanał.

> **Dlaczego to działa:** `Tile Tint (0–40%)` przesuwa kafelki ku palecie marki bez zacierania źródłowych obrazów; `Color Blend (0–40%)` daje łagodniejszy wariant na warstwy tła.

### Typograficzna sztuka ścienna — szkoły, księgarnie, kawiarnie, muzea

Twórz literackie lub edukacyjne plakaty silnikiem Symbol Mosaic: portret autora zbudowany z glifów — Hanzi tworzące Murakamiego, litery sonetu tworzące Szekspira albo hieroglify tworzące faraona. `black_on_white` czyta się jak klasyczna typografia redakcyjna; `white_on_black` pasuje do ciemnych, nowoczesnych wnętrz.

> **Dlaczego to działa:** zerowy koszt biblioteki (fonty zastępują tysiące zdjęć), siedem rodzin fontów od CJK po pisma starożytne i wyjście 16K, które trzyma jakość w A0 i większych.

---

## Wymagania

- Windows 11, 64-bitowy (Windows 10 powinien działać, ale nie był sprawdzany)
- Tylko przy uruchamianiu z kodu źródłowego: Python 3.10, 3.11 albo 3.12; wymagane wersje NumPy i Pillow nie mają wydań dla 3.13 i nowszych
- Pamięć: 8 GB, a 16 GB do 16K z bardzo dużej biblioteki. Zmierzony szczyt w 8K: 0,7 GB przy 5000 zdjęć, 2,7 GB przy 422 tys.; w 16K 2 GB i do ok. 4 GB
- Dysk: 0,4 GB na zainstalowany program (z kodu źródłowego ok. 0,7 GB z historią i 0,3 GB na pakiety Pythona), 0,75 lub 3 GB na pakiet zdjęć; jedna mozaika 16K zajmuje ok. 100 MB
- Karta graficzna nie jest potrzebna
- Z kodu źródłowego także: `customtkinter`, `Pillow`, `numpy`, `scipy`, `scikit-image`, `scikit-learn`, `opencv-python-headless`, `matplotlib`, `fonttools`, `imagehash`, `requests`, `aiohttp`, `python-dotenv`, `tqdm`
- PyTorch (opcjonalnie — tylko dla uśpionego modułu głębi)

Pełna lista: `requirements.txt`.

---

## Rozwiązywanie problemów

**P: `downloader_v2` zwraca 429 Too Many Requests**
O: Odczekaj ~1 godzinę. Poziom `starter` działa bez klucza; dla `public` / `extended` zarejestruj klucz Openverse (zobacz `.env.example`). Pakiety zdjęć nie potrzebują klucza i nie mają takiego limitu.

**P: Render 16K zawodzi lub się wykrzacza**
O: Zamknij inne aplikacje i upewnij się, że masz kilka GB wolnego RAM (16K niewypukły osiąga szczyt rzędu ~4 GB). Alternatywnie renderuj w 8K.

**P: OSTRZEŻENIE o niekompatybilnym indeksie**
O: Kliknij **„Update / Create Index"** w GUI, aby przebudować `smart_index.pkl` z aktualnym schematem cech (np. po aktualizacji ze starszej wersji indeksu). Przełączanie `--edge-aware` **nie** wymaga przebudowy — indeks jest zawsze 79-wymiarowy.

**P: Symbol Mosaic pokazuje puste pola lub grupa wygląda na pustą**
O: Przebuduj indeks fontów po dodaniu fontów lub zmianie grup: **„Update / Create Font Index"** lub `python -m src.indexer_typo` (dodaj `--full-scan` dla pełnych bloków CJK + Hangul).

**P: Panel podglądu mówi „Select image and load index"**
O: Wczytaj zarówno obraz wejściowy, jak i indeks (sidebar dla Smart, „Load Typo Index" dla Symbol), a następnie kliknij **Generate Preview**.

---

## Znane ograniczenia

- Render 16K trzyma całe płótno w pamięci; render 16K niewypukły (kite/spectre) osiąga szczyt rzędu ~4 GB RAM (square/hexagon są lżejsze). Wyjście nie jest jeszcze dzielone na fragmenty.
- Wersje polska, niemiecka i hiszpańska obejmują sam program; techniczne komunikaty silników w konsoli pozostają po angielsku.
- GUI jest zorientowane na Windows. CustomTkinter działa na Linux/macOS, ale obsługa fontów i założenia co do ścieżek plików są pod Windows.
- Tile Tint używa interpolacji liniowej per-piksel w przestrzeni RGB.
- Hostowana przeglądarka Deep Zoom zawiera trzy pełne mozaiki 16K (foto · symbol · spectre) plus dwa kształty 8K; pełne piramidy to łącznie ~165 MB, z zapasem w budżecie GitHub Pages.
- Filtr CC0/PD w `downloader_v2` ufa metadanym źródła — rzadkie fałszywe trafienia na treściach wgrywanych przez użytkowników są zgłaszane do źródeł.
- Repozytorium jest duże (~200 MB hostowanych kafelków Deep Zoom 16K dla galerii na żywo + ≈120 MB dołączonej biblioteki fontów + historia gita); klon z `--depth 1` pobiera ok. 350 MB, pełny więcej. Kafelki i fonty są commitowane dla bezproblemowej konfiguracji (galeria na żywo + Symbol Mosaic), więc pierwszy klon zajmuje kilka minut przy typowym łączu.
