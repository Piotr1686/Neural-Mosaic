# last_session.md

**Sesja:** 2026-12-31 12:43
**Status:** ✓ Zakończona poprawnie
**Punkt odniesienia (git):** 0646e8b @ main (wypchnięte)

---

## ▸ NASTĘPNY KROK (zacznij tutaj)

**S8, część 3: paczka programu.** Próbna paczka PyInstaller bez PyTorch (wejście `src/gui.py`, zasoby `assets/fonts`, `icon`, `lang`, `packs`, `shape_schemes`), uruchomiona poza projektem; zmierzyć rozmiar i sprawdzić, czy dane trafiają do `%LOCALAPPDATA%/Neural-Mosaic`. Najpierw to, bo instalator, ZIP i budowanie na GitHubie opierają się na tej paczce. Opis: `PLAN_POPRAWKI.md`, sekcja S8. Model: Opus.

## Co zrobiono

- ✓ Zastępcy brakujących zdjęć: 2 na każdy wiersz list, używani przy 403/404 (`1f210ab`).
- ✓ Sprawdzone, czy brak pakietu 40 tys. szkodzi w 16K: trochę, ale zysk dają głównie wycinki; pakietu nie dodajemy. Pomiary w `memory/biblioteka-zdjec.md`, obrazy w `output/porownanie_40k/`.
- ✓ Dwa razy więcej wycinków (1000 / 4000), bez nakładania, z pierwszeństwem motywu (`c10fb30`); papuga i krajobraz w pakiecie 20 tys.: błąd koloru o ok. 6% mniejszy.
- ✓ Dane użytkownika poza folderem programu, Windows i Linux: `src/app_paths.py` (`7e34eb7`). Okno programu sprawdzone z osobnym folderem; w zbudowanej paczce i na Linuksie jeszcze nie.
- ✓ Plan: AppImage jako S8b (`0646e8b`).
- Testy: 998 przeszło.

## Co zostało

- [2026-12-30] `docs/tiles` (galeria na żywo) nadal pokazuje starsze mozaiki, część z ludźmi; podmiana to decyzja usera (rozmiar repo, zgody).
- [2026-12-30] `assets/examples/` (ok. 34 MB) nie jest już używane przez README; wzory znaków są tam negatywami. Usunięcie: decyzja usera.
- [2026-12-30] GitHub: ostatnie wydanie to v5.0.0; nowe przy S8.
- [2026-12-30] LoremFlickr odpowiada 401 (także bez problemu z certyfikatem), więc ta część `src/downloader.py` nie działa; naprawić albo usunąć źródło.
- [2026-12-30] Niewidoczny rząd kafli nad kadrem w siatce `rectangle_3x1` (`_do_render`, brak sprawdzenia `safe[3]<=safe[1]`); sprawdzić inne siatki i wpływ na goldeny.
- [2026-12-30] Fiolet i róż nadal słabe także z wycinkami; do rozważenia wycinki z Openverse (1041 gotowych, `output/braki_kolorow/wycinki_A/`): papuga 7,85 → 7,64.
- [2026-12-29] Do rozważenia: wybór jednej z 3 pozycji wycinka (środek i krańce) wg koloru i motywu.
- [2026-12-29] `src/downloader.py`: do 60 zapytań naraz; LoremFlickr ma różne licencje CC i według opisu serwisu nanosi napisy na zdjęcia.
- [2026-12-29] Prywatny adres usunięty z plików, ale zostaje w historii gita; wyczyszczenie = przepisanie historii i wymuszony push (decyzja usera).
- [2026-12-30] S7: zostały teksty postów (`PLAN_SEO.md`) i `docs/tiles/`.
- [2026-12-28] Tag Google Search Console: userowi przypomniano 2026-12-31, niezrobione; backlinki dopiero po S8 (`PLAN_SEO.md`).
- [2026-12-30] **S8: instalator dla Windows 11** w GitHub Releases, przed postami. Zrobione: zastępcy zdjęć, dane poza folderem programu. Zostało: paczka PyInstaller + Inno Setup i ZIP (przycisk otwierający folder danych, miejsce na własne fonty), kopia 5000 zdjęć, wydanie i przycisk „Pobierz dla Windows” w 4 README. Potrzebny Windows 11 bez Pythona (inny komputer lub maszyna wirtualna; user ma to przemyśleć). Szczegóły i „Gotowe, gdy” w `PLAN_POPRAWKI.md`.
- [2026-12-31] **S8b: AppImage dla Linuksa**, po wydaniu dla Windows; najpierw sprawdzić okno programu w WSL. Gotowe, gdy: na czystym Linuksie z pulpitem plik uruchamia się, pobiera pakiet i tworzy mozaikę.
- [2026-12-31] **S9: druga lista zdjęć z Open Images**, po S8. Szczegóły w `PLAN_POPRAWKI.md`.
- [2026-12-31] Pełny pakiet zdjęć nigdy nie pobrany (tylko próby do 700 zdjęć); „ok. 5 minut” w 4 README to szacunek. Sprawdzić przy S8.
- [2026-12-31] Niemiecki i hiszpański (program i README): przydałoby się sprawdzenie przez osobę, dla której to język ojczysty.
- [2026-12-29] P4 (odpryski na brzegu kadru w voronoi/pebbles/phyllotaxis/sunflower): niesprawdzone.
- [2026-12-29] `zigzag`, `stitch`, `kintsugi` na łukach nadal upraszczają się do linii.
- [2026-12-29] (przeniesione) Ponowna kalibracja `freq_tolerance_de`. PLAN_FRACTAL F1a. Hero panorama nieopublikowana.
- [2026-12-30] `koch_snowflake`: miniatury układów ok. 14 s, grupy w 16K niezmierzone.

## Wcześniej wykonane

- README od nowa w 4 językach i główny obraz: papuga `spectre` 16K (`903b7ba`, `0c2de2c`).
- Program po polsku, niemiecku i hiszpańsku; pakiety zdjęć 5 i 20 tys. w GUI i CLI (`05f8e3f`, `6ee7b35`).
- Symbol Mosaic nie wychodzi już jako negatyw (`33739ab`); bez przycisku „Sztuka z muzeów” (`ba8253d`).
- Pobieranie przy AVG (`f000917`); ikona i znak spectre (`4f18c37`, `f1fa72d`).
- Osobne cechy dla 7 proporcji kafla (`b1a1b73`).
- Indeks ze środkowego wycinka i wycinki w listach pakietów (`52cf902`).
- Listy zdjęć COCO z licencjami (`a3663a0`).
- Grupy i supergrupy dla 49 kształtów (`b399ff8`, `b730d37`, `f8c106f`).
- Palety schematu i motywy okna (`8a80474`, `9f3fe97`).
- S6b: szwy bez czerni, promień powtórzeń 3,5 (`203644a`).

## Aktywne pliki

- `src/app_paths.py`, `src/gui.py`, `src/photo_packs.py`, `src/tools/build_photo_packs.py`, `assets/packs/*.csv.gz`, `tests/test_app_paths.py`, `tests/test_pack_download.py`, `tests/test_photo_packs.py`
- Poza gitem: `output/porownanie_40k/` (obrazy i `skrypty/`), `output/pakiety_zdjec/` (listy, dane COCO, `stare_listy/`), `output/braki_kolorow/`, `output/galeria/` (mozaiki do README, `render.py`, `typo.py`, `demo.py` nagrywa GUI, `index_pub.pkl` = indeks bez zdjęć prywatnych)

## Otwarte pytania

- Powiadomienie „Jest nowa wersja” z linkiem, przed wersją beta: zaproponowane 2026-12-31, bez wyraźnej decyzji usera; nie ma go w planie.
- **P5:** czy zostawić wszystkie `sunflower_*` i `phyllotaxis` (bez ramek bardzo podobne)? Decyzja usera.
- User ma obejrzeć w GUI: układy grup, motywy, podgląd znaków, `calligraphy`, `sinusoid`.
- Podmiana mozaik w `docs/tiles` i usunięcie `assets/examples/`: decyzje usera (wyżej w „Co zostało”).
