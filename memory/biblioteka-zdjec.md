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
