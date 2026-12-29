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
