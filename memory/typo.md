# TypoEngine i fonty

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Architektura -->
[2026-04-18] **TypoEngine — font/symbol mosaic**
- Silnik w `src/engine_typo.py`, indeks w `data/typo_index.pkl`
- Glify renderowane PIL, dopasowanie po density (jasność)
- Grupowanie fontów: `src/font_groups.py` — 7 grup (A_cjk, B_ancient, C_symbols, D_latin_clean, E_decorative, F_handwriting, G_uncategorized)
- Tryby: black_on_white, white_on_black, color_on_white, color_on_black
- color_on_white: HLS clamping l≤0.45, s≥0.4; color_on_black: l≥0.55, s≥0.5
- Posteryzacja przez PIL quantize(MEDIANCUT) — palette_size 8/16/32/None
- Parametr variation (domyślnie 20): niższy = ostrzejszy, wyższy = organiczny

<!-- dawna sekcja: Rozwiązane problemy -->
[2026-12-29] **Łacinka odfiltrowana z egzotycznych grup fontów** (`_is_native` w `engine_typo.py`) — fonty hieroglifów, arabskie itd. niosą też litery łacińskie: 14-55% znaków tych grup. Zakres i największa luka gęstości bez zmian, szum tonalny bez zmian (A, B, C); `G_uncategorized` +0,5..0,7 na 255.
- PUŁAPKA: `Yarndings*` rysuje ORNAMENTY na kodach A-Z/0-9 → wyjątek po nazwie fontu. Fonty spoza `FONT_GROUPS` nigdy nie są filtrowane.
- Zakładka Symbol startuje bez zaznaczonych grup; zaznaczenie pokazuje losowe znaki z biblioteki silnika (`src/glyph_preview.py`).

<!-- dawna sekcja: Zewnętrzne zależności i integracje -->
[2026-04-18] **Fonty w assets/fonts/**
- 105+ plików .ttf, w tym IBM Plex Mono (14 wariantów), JetBrains Mono (variable), Inconsolata (variable)
- Wszystkie na dysku — nie pobieraj nic
- Indeks fontów trzeba przebudować po zmianach: `python -m src.indexer_typo`

[2026-12-30] **Negatyw naprawiony** (`_do_render`): `density` z indeksera to średnia jasność czarnego znaku na bieli, więc 0 = pełny blok, 1 = kropka. Silnik traktował ją jak ilość tuszu i w obu trybach odwracał obraz. Teraz `black_on_white`: jasność^1.1, `white_on_black`: 1 - jasność^0.8. Indeksu nie trzeba przebudowywać.
