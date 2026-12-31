# Biblioteka zdjęć: pakiety, dosypanie, CLIP

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Aktywne TODO (długoterminowe) -->
[2026-12-29] **PLAN: pakiety zdjęć Starter / Medium / Extended (5 / 20 / 40 tys.)** — zaakceptowany przez usera
- **Dobór liczy się bardziej niż liczba.** „Dobór do potrzeb" = k-means na fragmentach (5x5 LAB) prawdziwych zdjęć, potem najbliższe nieużyte zdjęcie do każdego środka. Mediana dE, kwadraty, pakiety z COCO: 3K 7,1 / 6,4 / 6,3 (cała biblioteka 6,1); 8K 8,0 / 7,2 / 7,1 (6,8); siatka 16K 8,4 / 7,6 / 7,4 (6,9). Losowe 5000: 10,6-11,1.
- ⚠ **Farthest-point sampling (`curate_starter.py`, obecny Starter) wypada GORZEJ niż losowanie** (12,7 vs 10,2): wybiera kolory skrajne, rzadkie w zdjęciach.
- ⚠ Strata rośnie z rozdzielczością (więcej kafli): nie wnioskować o 16K z 8K. Tani pomiar 16K: kafle 37 px na kadrze 7680 (ta sama liczba kafli).
- **Rozdajemy LISTĘ numerów COCO, nie zdjęcia**: program pobiera je z publicznego serwera COCO (oryginały ok. 640 px zamiast lokalnych 250 px). Pakiety zawierają się w sobie. PD12M odłożone: przed pobraniem nie zna się kolorów.
- Licencje (unlabeled2017): ok. 69% niekomercyjne, 26% wolne, 5% bez prawa do przeróbek (te pomijać). Lista ma zawierać licencję i link; w GUI przełącznik „tylko wolne licencje" (jakość tej puli niezmierzona).
- Indeks liczy kolor z CAŁEGO zdjęcia, a render wkleja środkowy wycinek; naprawa dała ok. 0,1 dE dla kwadratów, wydłużone kafle niezmierzone. Nie przycinać zdjęć przy pobieraniu (kształt nieznany).
- Skrypty i dane: `output/pakiety_zdjec/` (poza gitem).
- [2026-12-30] **Przycinanie czy ściskanie kafli (decyzja usera: zostaje przycinanie, indeks z wycinka = krok 2 następnej sesji).** `_smart_crop` bierze ZAWSZE środek (nie najlepszy fragment); w bibliotece 80% zdjęć nie jest kwadratowych, z typowego kafel kwadratowy traci ok. 25%. Pakiet 20 tys., 8K, mediana dE papuga / krajobraz: obecnie 9,29 / 8,49; całe ściśnięte 9,18 / 8,26; wycinek + indeks z wycinka 9,05 / 8,30. Papuga `rectangle_3x1`: obecnie 8,75, ściśnięte 8,65 (szczegół 5x5 12,52 → 11,78), ale postacie wyraźnie spłaszczone. Obrazy: `output/kadrowanie/`. Rekomendacja: zostać przy przycinaniu, liczyć indeks z wycinka.

[2026-12-29] **Listy pakietów gotowe, próba pobrania udana** — `src/tools/build_photo_packs.py` (ok. 90 s) → `output/pakiety_zdjec/pack_all.csv` i `pack_free.csv` (po 40 tys.; kolumna `pack` = najmniejszy pakiet ze zdjęciem; licencja i strona Flickr przy każdym)
- Pula COCO w bibliotece: 241 625; bez NoDerivs 163 871; tylko wolne 63 215. W `pack_all` 61% to licencje niekomercyjne.
- Mediana dE, kwadraty, 4 zdjęcia na 2880 px, kafel 37 px: wszystkie 7,51 / 7,00 / 6,90, wolne 7,84 / 7,51 / 7,48 (5 / 20 / 40 tys.). 40 tys. prawie nic nie daje ponad 20 tys.
- Liczba kafli jak w 16K (1 zdjęcie): wszystkie 8,42 / 7,93, wolne 9,00 / 8,68 (5 / 20 tys.); najczęstsze zdjęcie użyte 273-332 razy. 40 tys. w tej skali niezmierzone.
- ⚠ Nie porównywać z wcześniejszymi liczbami (7,1 / 6,4 / 6,3; 7,29): inne ustawienia renderu. Stara lista bez NoDerivs w tych samych warunkach: 7,77.
- **Porównanie 8K z biblioteką publiczną usera (422 tys.)**, kwadraty 50 px, mediana dE papuga / krajobraz / las / brama: publiczna 7,59 / 7,46 / 6,70 / 4,95; 20 tys. 9,29 / 8,49 / 7,34 / 5,70; 5 tys. 9,89 / 9,26 / 8,03 / 5,91. Obrazy: `output/porownanie_8K/`.
- **Więcej COCO nie pomaga na nasycone kolory:** cała dozwolona pula (164 tys.) na papudze 9,27 = tyle co 20 tys.; krajobraz 8,18. Dodatek 2 tys. zdjęć spoza COCO (głównie jedzenie, wnętrza, picsum), dobrany do braków: papuga 8,37, krajobraz 8,40. Obecne ok. 1040 zdjęć Openverse/Met dodane bez doboru: 9,23. Zdjęć food/places/dog nie rozdawać bez sprawdzenia licencji; dodatek zebrać z wolnych źródeł (`downloader_v2`).
- **Plan usera (zaakceptowany): prywatne zdjęcia (zdjęcia z Kanarów, 1614; ścieżka tylko w `output/braki_kolorow/priv.py`) jako przykłady zdjęć wejściowych użytkowników**, a skrajne kolorystycznie wskazują, czego brakuje w pakiecie. Nie są kaflami i nie opuszczają dysku. Kroki: (1) ✓ wzorce, (2) ✓ mapa braków, (3) celowane szukanie w wolnych źródłach, (4) sprawdzian na 532 odłożonych zdjęciach (całe dni, z papugą) i kontrola, że zwykłe zdjęcia nie tracą.
- Wynik 1-2 (`output/braki_kolorow/`, skrypty tamże): wystarczy 100 wzorców (99,8% brakujących kolorów; 100 losowych 98,0%). Brak = średni ΔE koloru do 10 najbliższych kafli. Na zdjęciach z Kanarów 12,5% powierzchni ma brak >10, na innych 21,6%. Największe luki: fiolet 30, jasna żółć-limonka 25, róż 25, turkus 19, złoty 17,5, czerwień 17. Całe COCO prawie ich nie zmniejsza. Kolorów fiolet/róż/turkus/limonka/mocna czerwień zdjęcia z Kanarów nie pokazują, więc wzorce trzeba uzupełnić innymi.
- **[2026-12-30] Próba dodatku „kolory” (krok 3-4) zrobiona. Wniosek: brakuje nie zdjęć, tylko WYCINKÓW.** Openverse: 855 miniatur CC0/PDM (62 hasła, 59 MB, 4 min). Mediana dE 8K, kwadraty 50 px, papuga / krajobraz / las / brama:
  - pakiet 20 tys.: 9,29 / 8,49 / 7,34 / 5,70; + 855 całych zdjęć Openverse: 9,11 / 8,48 / 7,31 / 5,68 (prawie nic: kolor zajmuje część kadru, mediana nasycenia całego zdjęcia 18)
  - + 1041 wycinków z Openverse (A): 8,70 / 8,25 / - / -
  - + 2000 wycinków z TYCH SAMYCH zdjęć pakietu (B): 7,85 / 7,26 / 7,23 / 5,54
  - + A i B: 7,64 / 7,19 / 7,21 / 5,54 (biblioteka publiczna usera, 422 tys.: 7,59 / 7,46 / 6,70 / 4,95)
  - 532 odłożone zdjęcia, fragmenty z brakiem >10: 12,9% → 8,9% (B) → 8,8% (A+B); publiczna 6,5%.
  - Wycinek = kwadrat o boku 1/2 krótszego boku, chroma >= 25, do 2 z jednego zdjęcia, dobór k-means do braków bez zdjęć testowych. Wada: część wycinków to gładkie tło bez motywu (ściana, niebo, kort). Fiolet, róż i turkus nadal słabe.
  - Skrypty: `output/braki_kolorow/` (`ov.py`, `pobierz.py`, `ocena.py`, `wycinki.py`, `render8k.py`), licencje: `openverse.csv`, obraz: `porownanie_papuga.png`.
- **[2026-12-30] WDROŻONE: indeks liczony ze środkowego kwadratu** (`square_box` w `indexer_smart.py`, schemat `5x5_edge_crop`; stare indeksy działają z komunikatem; kopia: `data/smart_index_5x5_edge.bak.pkl`). Mediana dE 8K, kwadraty 50 px, papuga / krajobraz / las / brama:
  - biblioteka publiczna 422 tys.: 7,59 / 7,46 / 6,70 / 4,95 → 7,32 / 7,24 / 6,43 / 4,75
  - pakiet 20 tys. (lista dobrana na nowo): 9,29 / 8,49 / 7,34 / 5,70 → 8,98 / 8,28 / 7,02 / 5,36; z 2000 wycinków: 7,66 / 7,54 / 6,86 / 5,25
- **Wycinki w listach pakietów** (`build_photo_packs.py`): 1 na 10 zdjęć (500 / 2000 / 4000), kolumna `crop` = "lewo góra bok" (ułamki szerokości, wysokości i krótszego boku; `crop_box()`), pusta = całe zdjęcie. Program pobierający musi je dopiero obsłużyć. Poprzednie listy: `output/pakiety_zdjec/stare_listy/`.
- **[2026-12-30] Osobne cechy dla 7 proporcji kafla: kod `b1a1b73`, indeks podmieniony 2026-12-30** (kopia poprzedniego: `data/smart_index_5x5_edge_crop.bak.pkl`). Schemat `5x5_edge_aspects`: `grids` uint8 (N, 7, 5, 5, 3), proporcje 1:3, 1:2, 1:1,41, 1:1, 1,41:1, 2:1, 3:1; silnik zamienia na cechy tylko potrzebne zestawy (`_feature_banks`, ok. 140 MB każdy przy 450 tys. zdjęć), odbicie liczy na cechach celu. Plik 167 → 406 MB. Bez `grids` (stary indeks albo inna liczba zdjęć niż w `paths`) działa jeden zestaw kwadratowy.
  - Wyraźnie wydłużone kafle ma ok. 25 z 49 kształtów (lista: `output/pakiety_zdjec/proporcje.txt`).
  - Prototyp, 4K, pakiet 20 tys. z wycinkami, mediana dE na polach 16 px, papuga / krajobraz: `weave` 9,13→8,58 / 9,18→8,56; `brick_wall` 8,29→7,69 / 8,54→8,11; `pinwheel` 7,82→7,35 / 8,15→7,66; `sunflower_grande` 8,49→8,07 / 8,04→7,95; `penrose` 8,44→8,18 / 8,30→7,92; `cairo` 8,28→8,03 / 8,19→8,03; `romb` 7,95→7,77 / 8,25→8,14; kontrola `kites` bez zmian.
  - Biblioteka publiczna (422 tys.), 4K, `krok2.py`, mediana dE stary → nowy, papuga / krajobraz: `brick_wall` 6,04→5,15 / 6,47→5,92; `rectangle_3x1` 6,17→4,75 / 6,76→5,59. Pola z dE >10: 18-26% → 11-16%. Kafle kwadratowe bez zmian (cechy identyczne).
  - Szczyt RAM w 16K, 454 758 zdjęć, stary → nowy: `rectangle_3x1` 2,93→3,31 GB; `sunflower_grande` 2,89→4,02 GB (kafle o wielu proporcjach = więcej zestawów naraz); `spectre` nowy 4,03 GB. README („ok. 4 GB”) aktualne. Czas `rectangle_3x1` bez zmian.
  - ⚠ Dwa procesy dopisujące (`>>`) do jednego pliku w Windows nadpisują sobie wyniki: osobny plik na proces.
- ⚠ Siatka `rectangle_3x1` tworzy rząd kafli w całości nad kadrem (y = -33 przy wysokości 33): niewidoczne, próbkują czerń, zużywają kilka zdjęć. W `_do_render` sprawdzane jest tylko `safe[2]<=safe[0]`, bez `safe[3]<=safe[1]`. Naprawa może zmienić goldeny.
- **Pierwszy pomiar kształtów wydłużonych:** `rectangle_3x1`, pakiet 20 tys. bez wycinków, papuga / krajobraz: stary indeks 8,76 / 8,62; kwadrat 8,69 / 8,43; cechy z wycinka 3:1 7,75 / 7,67. Skrypt: `output/pakiety_zdjec/krok2.py` (zmienna `ASPEKT`).
- ⚠ [2026-12-30] **AVG podmienia certyfikaty HTTPS**, więc `requests` w env mosaic zgłasza SSLError (Openverse, GitHub, PyPI, Wikimedia); curl działa. Nie wyłączać weryfikacji: adapter z `ssl.create_default_context()` (magazyn Windows), **NAPRAWIONE 2026-12-30:** `new_session()` w `src/net.py`, używać do każdego pobierania przez `requests`; `aiohttp` sam korzysta z magazynu Windows. Openverse bez konta: 10 wyszukiwań dziennie, z kontem z `.env`: 10 000.
- Próba 500 zdjęć, 6 połączeń: 500/500 bez błędu, 23 s, 72 MB (śr. 144 KB). Szacunek: 5 tys. ok. 4 min i 0,7 GB; 20 tys. ok. 15 min i 2,9 GB; 40 tys. ok. 31 min i 5,8 GB.

<!-- dawna sekcja: Aktywne TODO (długoterminowe) -->
[2026-12-28] **ODŁOŻONE (opcjonalne): dosypanie zdjęć do biblioteki + ponowna kalibracja `freq_tolerance_de`** — decyzja usera: „na później, w razie czego"
- **Po co:** w płaskim niebie brakuje kafli w wąskim ΔE od jego koloru (~800 na zdjęciu testowym), więc `freq_tolerance_de` tylko wymienia szum na powtórzenia (tol=2,0: sky_std 5,23 / max 118 użyć). Więcej PASUJĄCYCH kafli poprawia obie rzeczy naraz.
- **Kiedy wrócić:** gdy na realnym renderze 8K nadal przeszkadzają powtórzenia lub szum. Główna wada jest już naprawiona (`4b675cc`), krok nie jest konieczny.
- **Jakie zdjęcia:** liczy się rodzaj, nie liczba — gładkie, jednolite kadry (niebo w różnych odcieniach i jasnościach, mgła, chmury, spokojna woda, śnieg, gładkie ściany).
- **Kolejność:** (1) odtworzyć sondę `freqtol_probe.py` (zaginęła ze scratchpada) w `src/tools/` i sprawdzić ją z tabelą @8K z 2026-08-20 na STARYM indeksie; (2) dodać zdjęcia do `data/library_public/tiles/`; (3) `python -m src.indexer_smart`; (4) sweep @8K, tol ∈ {0,5·1·2·4·8}, `freq_penalty=30`, `grout_preset=None`, bez blend/tint; (5) ustawić `DEFAULT_FREQ_TOLERANCE_DE` w `src/engine_smart.py`. Goldenów nie regenerować (fixture przypina 2,0).

<!-- dawna sekcja: Aktywne TODO (długoterminowe) -->
[2026-04-18] **feature/semantic-clip — CLIP semantic tile matching**
- Branch: `feature/semantic-clip`
- Cel: zamiana 3×3 LAB features w SmartEngine na CLIP embeddings (semantyczne dopasowanie)
- Status: branch UTWORZONY, ale implementacja CLIP jeszcze nie zaczęta
- Decyzja architektoniczna do podjęcia: rozszerzyć SmartEngine czy nowy SemanticEngine?

[2026-12-31] **Gdy zdjęcia z listy znikną** (decyzje usera): 2 zastępców na zdjęcie z COCO, kopia 5000 zdjęć na wolnych licencjach w wydaniu na GitHubie (S8), potem druga lista z Open Images (S9). Dziś 403/404 = zdjęcie pominięte, 30 błędów z rzędu = koniec. Flickr nie jest potrzebny do pobierania: pliki idą z serwera COCO. Przycisk „Sztuka z muzeów” usunięty z GUI: 500 zdjęć to za mało na dobrą mozaikę, a większość była z Openverse, nie z muzeów.

[2026-12-31] **Zastępcy brakujących zdjęć WDROŻENI** (S8, część 1). W `assets/packs/*.csv.gz` po każdym wierszu stoją 2 wiersze zastępców (kolumna `spare` = 1 lub 2, pusta = zdjęcie z pakietu); `pack_rows()` oddaje je w `row["spares"]`.
- Dobór: `python -m src.tools.build_photo_packs output/pakiety_zdjec --spares-only` (ok. 4 min) zostawia listy bez zmian i dobiera samych zastępców. Tylko dla pakietów do 20 tys.; przy 40 tys. na wolnych licencjach zabrakłoby zdjęć (pula 63 tys.).
- Odległość 5x5 LAB, mediana, 1. / 2. zastępca: zdjęcia wszystkie 0,515 / 0,589, wolne 0,658 / 0,882; wycinki 0,301 / 0,337 i 0,377 / 0,450. Na podglądzie 40 par wycinki bardzo podobne, całe zdjęcia podobne ogólnie (jasność, główne kolory).
- Zastępca tylko przy 403/404, nie przy kłopotach z siecią. Bez zapisywania stanu: następne uruchomienie pyta o oryginał jeszcze raz, a zastępcy z dysku nie pobiera ponownie.

[2026-12-31] **Czy brak pakietu 40 tys. szkodzi w 16K? Trochę, ale głównie przez WYCINKI, nie zdjęcia.** Pomiar przy liczbie kafli jak w 16K (13,5-18 tys., kwadraty), wszystkie licencje, mediana dE papuga / krajobraz / las / brama:
- 5 tys.: 8,80 / 8,42 / 7,79 / 5,55; 20 tys.: 7,67 / 7,56 / 6,89 / 5,29; 40 tys.: 7,19 / 7,07 / 6,71 / 5,22
- 20 tys. zdjęć + wszystkie 4000 wycinków z listy 40 tys.: 7,19 / 7,23 / 6,85 / 5,26 (ok. 70% zysku; część tych wycinków pochodzi ze zdjęć spoza 20 tys.)
- drobne kafle (0.5, 54 tys. kafli), papuga: 8,28 → 7,69; `brick_wall`, krajobraz (37 tys. kafli): 6,63 → 6,05; wolne licencje, papuga / krajobraz: 8,13 → 7,66 / 7,69 → 7,17
- Obrazy: `output/porownanie_40k/`. Dawniejsza uwaga „40 tys. prawie nic nie daje” była z pomiaru bez wycinków.
- **Próba: 20 tys. zdjęć + 4000 wycinków z TYCH SAMYCH zdjęć, bez nakładania, najwyżej 2 z jednego** (skrypty: `output/porownanie_40k/skrypty/`). Mediana dE papuga / krajobraz / las / brama:
  - bez pierwszeństwa motywu: 7,10 / 6,95 / 6,87 / 5,28 (27% wycinków gładkich)
  - z motywem w paśmie 0,15 (3 ΔE): 7,16 / 6,99 / 6,88 / 5,27 (9% gładkich; obecnie 32%); papuga i krajobraz w prawdziwym 16K
  - pasmo 0,30: 7,26 / 7,33 na papudze i krajobrazie (5% gładkich): za drogo
  - „gładki" = średnia różnica jasności sąsiednich pikseli wycinka 40 px poniżej 4
- **WDROŻONE 2026-12-31 (decyzja usera): 1 wycinek na 5 zdjęć (1000 / 4000), bez nakładania, z pierwszeństwem motywu (`CROP_BAND` 0,15, `crop_spots`).** Pakietu 40 tys. nie dodajemy. Zdjęcia w listach te same; poprzednie listy: `output/pakiety_zdjec/stare_listy/*_20261231.csv`.
  - Mediana dE papuga / krajobraz przed → po: wszystkie 20 tys. 7,67→7,15 / 7,56→7,10; wolne 20 tys. 8,13→7,64 / 7,69→7,23; wszystkie 5 tys. 8,80→8,35 / 8,42→8,41.
  - `build_photo_packs ... --keep-photos` dobiera na nowo wycinki i zastępców (ok. 6,5 min), `--spares-only` samych zastępców. Pełne budowanie zmienia ok. 6% listy (k-means na GPU).
