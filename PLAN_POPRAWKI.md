# PLAN_POPRAWKI.md - poprawki GUI, ramek i brzegów

**Utworzony i zaakceptowany:** 2026-12-28
**Zasady:** po każdym sprincie testy + commit; przed zmianą modelu STOP i przypomnienie
userowi, jaką komendę `/model` ma wpisać (prosił o to wprost).
Sprinty po kolei, bo S2 unieważnia goldeny, a S4 i S7 zależą od S2/S3.

| Sprint | Zakres (numery z listy usera) | Model | Status |
|---|---|---|---|
| S0 | Goldeny 5 brakujących kształtów | Sonnet | [x] |
| S1 | GUI: 2, 10, 11 | Sonnet | [x] |
| S2 | Brzegi i odległości: 9, 14 | Opus | [x] |
| S3 | Style ramek: 4-8 | Opus | [x] |
| S4 | Podgląd ramek na żywo: 1 | Sonnet | [x] |
| S5 | Grupy w penrose: 3 | Opus | [x] |
| S6 | Audyt 49 kształtów + raport: 13 | Opus | [x] |
| S6b | P1-P3 z audytu | Opus | [x] |
| S7 | Galeria: 12, opis k-d tree, teksty postów | Sonnet | [x] README i strona (2026-12-30); zostały posty i `docs/tiles` |

## S0 - goldeny
`tests/test_golden_shapes.py` nie obejmuje: `brick_wall`, `hexagon`, `rectangle_3x1`,
`romb`, `triangle`. Dodać po 2 hashe (border True/False), sprawdzić w 2 procesach
(różny PYTHONHASHSEED). Istniejące 88 hashy ma zostać bez zmian.
Po S0: `docs/index.html` "44 of the 49" -> wszystkie 49.

## S1 - GUI (`src/gui.py`)
- **2:** `_on_mirror_toggled` / `_on_edge_aware_toggled`: kliknięcie jednej opcji
  odznacza drugą, żadna nie jest blokowana (dziś `state="disabled"`, także przy
  tworzeniu `check_edge_aware`). Obie mogą być wyłączone.
- **10:** `combo_borders` = Off lub Gap -> level/style/color nieaktywne; Grout -> aktywne.
  Outline (level) nieaktywny też dla kształtów spoza `_HIERARCHICAL_GROUT`.
- **11:** checkbox raportu kafli usunąć z GUI; w CLI `--save-used-tiles` zostaje.
  W to miejsce "zapisz ustawienia renderu": JSON obok mozaiki (wejście, rozdzielczość,
  mnożnik, kształt, mirror, edge-aware, ramki, blend, tint).

## S2 - brzegi i odległości (`src/engine_smart.py`)
- **Zdjęcie testowe (Mosaic_01-23):** `D:\INNE\KANARY_najlepsze_fotki\20230723_104612.jpg`
- **9, przyczyna:** `_polygon_sector` oraz osobne gałęzie `kites` i `spectre` wklejają
  crop na czarne tło, a `_mean_fill_outside_mask` liczy średnią z całej maski, więc
  razem z czernią spoza kadru. Naprawa: średnia i `_mask_cell_weights` tylko z części
  maski WIDOCZNEJ w kadrze. Trzy ścieżki, nie jedna (por. lekcja `kites`).
  Sprawdzić też cechy krawędziowe (edge-aware).
- **Pomiar wyjściowy** (Mosaic_01, niebo, górna krawędź): piksele L<50 w pasie 0-40 px
  15,5%, w pasie 150-300 px 1,2%. Najgorszy: `koch_snowflake` (różnica L do -45).
- **14b:** w ścieżce maskowanej `dists_w_*` to kwadraty; przejść na prawdziwe odległości.
- Oba w jednym sprincie = jedna regeneracja goldenów. `square` musi zostać bit-w-bit.
- **14a:** `forbidden_indices` tylko ZMIERZYĆ (jak często wszystkie kafle w paśmie są
  zakazane); nie ograniczać bez wyniku.
  **Zmierzone:** całe pasmo zakazane w 0,1-1,7% sektorów (najwięcej triangle 1,5%,
  kites 1,2%, hexagon_romb 1,1%), całe top-200 nigdy. Ograniczanie zbędne.
- **Wynik 9** (górne 40 px, ciemne piksele przed -> po): koch_snowflake 8K 16,4% -> 0,7%,
  kites 4K 20,3% -> 0,7%, penrose 4K 12,8% -> 0,1%.
- **14b, koszt:** o 5-12% mniej unikalnych kafli w kształtach maskowanych (kara
  antypowtórzeniowa działa teraz tak samo jak w `square`, wcześniej była mocniejsza).
- **14c:** sylwetka jaszczurki dla `escher_hex`: NIE robić.

## S3 - style (`src/grout.py`)
Najpierw plansza próbek (penrose + kształt o krzywych brzegach, thin/medium/thick)
do akceptacji usera, dopiero potem wdrożenie.
- **4 neon:** miękka poświata (rozmycie, mieszanie rozjaśniające) + jasny rdzeń;
  kolor czarny -> cyan. Dziś czarny daje ciemną smugę i szary środek.
- **5 bevel:** jedna próba światła/cienia WEWNĄTRZ kafla; brak akceptacji = usunąć.
- **6 rope:** obecny wzór -> nazwa `sinusoid`; nowy `rope` = gruby pas ze skośnymi,
  cieniowanymi splotami (wymaga minimalnej szerokości, żeby był czytelny).
- **7 squiggle:** usunąć.
- **8 brush:** usunąć, w zamian **`taper`**: jeden wielokąt na krawędź, ok. 30% grubości
  przy narożnikach i 130% w środku. Krzywe brzegi (scales/truchet/puzzle): najpierw
  połączyć odcinki w jedną krawędź, potem zwężać całość.
  Na planszy obok także `calligraphy` (grubość zależna od kierunku) do porównania.
- Przy okazji: `double` krzyżuje linie w narożnikach.
- `solid` musi zostać bit-w-bit. CLI/GUI biorą nazwy ze `style_names()`.

**Decyzja usera (2026-12-28):** bevel zostaje, `calligraphy` odrzucone, `sinusoid`
ma falę także na łukach. Plansza: `output/grout_proposals/s3/`.
**Zmiana decyzji (2026-12-29):** `calligraphy` jednak dodane do silnika.

## S4 - podgląd na żywo (`src/gui.py`)
- Po wyborze kształtu: schemat rysowany z geometrii silnika + aktualne ramki.
- Gdy jest podgląd ze zdjęciem: trzymać render bez fugi i przerysowywać samą fugę.
  Gap wymaga nowego renderu -> pokazać schemat.
- Zmiana każdego parametru Tile Borders odświeża (debounce, wątek poza Tk, token generacji).
- Render zdjęcia nadal wyłącznie przyciskiem Generate Preview.

## S5 - grupy w penrose
`Mosaic_04`, `07`, `08` są identyczne (md5): poziomy 2/3 były po cichu ignorowane.
Poziomy ma dziś tylko square/triangle/hexagon/kites/poincare. Uwaga: granice
superkafli P3 przecinają kafle, więc grupować kafle wokół wybranych wierzchołków
(rozety) lub inaczej, byle granice szły po krawędziach. Schemat do akceptacji.

**Wdrożone:** poziom 2 = gwiazda/łódka/sześciokąt (dokładny podział), poziom 3 = rozety
21-29 kafli wokół gwiazd. Schemat: `output/grout_proposals/s5/`. `penrose_p2` bez grup.

## S6 - audyt 49 kształtów
Raport: plusy, wady, konkretne propozycje. Już zauważone:
powtórzenia w niebie (te same samoloty, budynek w `scales`; por. odłożone dosypanie
zdjęć w MEMORY.md), ciemne punkty na szwach `koch_snowflake` bez ramek.
Z S2 (z lektury kodu, niezmierzone): `hexagon_romb` próbkuje zdjęcie z przesunięciem
o 1/4 kafla (`sample_offsets`), a potem nakłada maskę, która sama jest już przesunięta.
Kolor romba pochodzi więc spoza miejsca, w którym romb leży.

**Raport:** `RAPORT_KSZTALTY.md`.

## S6b - wdrożenie P1-P3 (`src/engine_smart.py`)
**Zrobione 2026-12-29.** Odstępstwa od planu: biblioteki poniżej 5000 zdjęć zostają przy
promieniu 1,5 (Starter: p95 dE +7..10 przy 3,5), więc golden `square` się nie zmienił (44 z 98
zregenerowane); koszt P3 na pełnej bibliotece to +0,10..0,20 dE, nie 0,1.
Zlecone przez usera 2026-12-29 na następną sesję. Przed S7, bo galeria będzie renderowana
od nowa. Wszystkie trzy w jednym commicie = jedna regeneracja goldenów.
Łatki były sprawdzone na kopii silnika: `output/audyt_s6/exp.py` (słownik `P`; katalog poza gitem).
- **P1, czarne kreski:** w `_do_render` płótno startowe `final_mosaic` = `target.convert("RGBA")`,
  gdy `border_mode` jest False; przy `Gap` zostaje czerń. Sprawdzić komunikat o kaflach,
  których nie udało się wczytać ("holes show the black background"): dziura pokaże teraz zdjęcie.
- **P2, hexagon_romb:** `sample_offsets` = zero dla trzech rombów (maska jest już przesunięta).
  Po usunięciu offsetów uprościć też wyliczanie `spx`/`spy`.
- **P3, powtórzenia:** `search_radius` = `base_s * 3.5` zamiast 1.5, jako nazwana stała.
  Klucz `_nkey` nie zawiera promienia: wystarczy, dopóki promień jest stały.
  Ryzyka do sprawdzenia: mała biblioteka (Starter, 500 zdjęć), gdzie zakaz może objąć całe
  top-200 (+1e6 dla wszystkich); czas i RAM mapy sąsiadów w 16K (ok. 5x więcej par).
  Jeśli Starter wypadnie źle: zmniejszać promień dla małych bibliotek.
- **Testy:** P1: render bez ramek białą biblioteką na białym zdjęciu nie ma ciemnych pikseli
  (dragon, koch_*); przy Gap czerń zostaje. P2: na zdjęciu z gradientem średnia próbki romba
  zgadza się ze zdjęciem pod maską. P3: ten sam kafel nie wraca w promieniu przy dużej bibliotece.
- **Goldeny:** zmienią się prawie wszystkie, TAKŻE `square` bez ramek (P3), pierwszy raz od
  pasma dE. Regeneracja: `python -m src.tools.regen_goldens`, potem `--check` z innym PYTHONHASHSEED.
- **Kryteria:** hexagon_romb dE ok. 5,0 (było 6,3); powtórzenia wśród 24 sąsiadów poniżej 1%
  na pełnej bibliotece; dE innych kształtów gorsze najwyżej o ok. 0,1.
- Zaktualizować README, jeśli podaje promień anty-powtórzeń (sekcja o regułach powtórzeń).
- **P4, P5** (odpryski na brzegu, podobne sunflower_*): bez decyzji usera nie ruszać.

## S6c - ikona okna: kafel spectre (`src/app_icon.py`, `src/gui.py`)
**Zrobione 2026-12-30** (zlecone przez usera, wybór: nr 2 "mosaic").
- Pliki w użyciu rysuje `python -m src.tools.gen_app_icon` (`assets/icon/`, `docs/favicon.ico`,
  `docs/img/logo.png`); `--proposals` odtwarza 5 propozycji w `assets/proposals/`.
- `app.ico` ma osobne rysunki dla 16-20 i 24-40 px: zmniejszona duża ikona zlewa się w gradient.
- customtkinter po 200 ms wstawia w podoknach własną ikonę, więc `set_window_icon` ustawia
  naszą ponownie po 300 ms. Nowe `CTkToplevel` = dopisać wywołanie.
- Znak jest też w panelu bocznym, na stronie i w README; neon w pustym podglądzie.

## S7 - galeria i teksty
- User wybiera 6-8 mozaik i renderuje je ponownie PO S2. `docs/tiles` = 218 MB, limit Pages 1 GB.
- Potwierdzić zgodę osób widocznych na zdjęciach. Nazwy plików bywają niezgodne z kształtem.
- k-d tree: biblioteka jest porównywana macierzowo, drzewo służy tylko do sąsiadów.
  Poprawić README (EN i sprawdzić PL), `docs/ARCHITECTURE.md`, szkice w `PLAN_SEO.md`.
- Szkice postów: 50 -> 49 kształtów, liczba testów.

## S8 - instalator dla Windows 11 (GitHub Releases)
Zaakceptowane przez usera 2026-12-30. Po S7, przed postami i backlinkami.
- **Warunki wstępne:** pobieranie pakietów zdjęć w GUI działa (także przy AVG); galeria gotowa.
- [x] (2026-12-31, `src/app_paths.py`, Windows i Linux) **Dane użytkownika:** biblioteka, indeksy, ustawienia i miniatury poza folderem programu
  (np. `%LOCALAPPDATA%`), bo w `Program Files` nie ma prawa zapisu. Dziś ścieżki są względne
  (`data/`, `assets/`). Uruchomienie z kodu źródłowego ma działać jak dotąd.
  Do zrobienia przy paczce: przycisk otwierający folder danych oraz miejsce na własne fonty użytkownika
  (dziś tylko `assets/fonts`, w zainstalowanym programie bez prawa zapisu).
- **Paczka:** PyInstaller bez PyTorch (`ai_core` nieużywany w silnikach), potem Inno Setup
  (skrót, `assets/icon/app.ico`, odinstalowanie) i wersja przenośna ZIP. Bez zdjęć;
  dołączyć licencje fontów. Rozmiar niezmierzony.
- **Budowanie:** GitHub Actions po tagu wersji, z sumą kontrolną SHA-256. Pierwsze wydanie: beta.
- **Zapasowa kopia pakietu zdjęć** (zaakceptowane przez usera 2026-12-31): 5000 zdjęć tylko na wolnych
  licencjach (`photos_free`, ok. 0,75 GB) jako plik ZIP w wydaniu na GitHubie, z `LICENCES.csv`
  (licencja i strona autora) i sumą SHA-256. Program sięga po nią sam, gdy serwer COCO nie odpowiada
  (dziś `GIVE_UP_AFTER` = 30 błędów z rzędu i koniec, bez drugiego źródła). Sprawdzić: przerwane
  pobieranie, komunikat dla kogoś, kto wybrał 20 tys. lub zwykłe licencje. Zdjęcie usunąć z kopii na
  prośbę autora.
- [x] **Zastępcy brakujących zdjęć** (zaakceptowane i zrobione 2026-12-31): przy budowaniu listy
  (`build_photo_packs.py`, wtedy znane są cechy) każde zdjęcie dostaje 2 zastępców najbliższych w 5x5 LAB,
  spoza listy, bez powtórzeń, z tej samej puli licencji; wycinek dostaje zastępczy wycinek. Program sięga
  po nich przy każdym braku (403/404), bez progu; ich licencje i autorzy też do `LICENCES.csv`.
  Nie pomaga, gdy nie działa cały serwer: od tego jest zapasowa kopia.
- **README EN/PL:** pobieranie na górze, informacja o ostrzeżeniu SmartScreen (brak podpisu).
- **Test na czystym Windows 11** bez Pythona: maszyna wirtualna lub inny komputer
  (Windows 11 Home nie ma Windows Sandbox).
- **Gotowe, gdy:** na czystym systemie da się zainstalować program, pobrać pakiet, zrobić
  mozaikę i odinstalować program.

## S8b - AppImage dla Linuksa (po wydaniu dla Windows)
Zaakceptowane przez usera 2026-12-31. Jeden plik do pobrania zamiast paczek `.deb`/`.rpm`.
- **Najpierw:** sprawdzić okno programu na Linuksie (na początek WSL na Windows 11): fonty, ikona
  (`app_icon.py` ustawia ją tylko na Windows), okna wyboru plików, skalowanie, skan fontów.
- **Ścieżki:** gotowe w S8 (`~/.local/share/neural-mosaic`); fonty w indeksie zapisane względnie, bo
  AppImage przy każdym starcie ma inną ścieżkę.
- **Budowanie:** GitHub Actions po tym samym tagu co Windows, suma SHA-256, jako beta.
- **Do tego czasu:** w README krótka instrukcja uruchomienia z kodu na Linuksie (sprawdzić ją przed dodaniem).
- **Gotowe, gdy:** na czystym Linuksie z pulpitem plik uruchamia się, pobiera pakiet i tworzy mozaikę.

## S9 - druga lista zdjęć: Open Images (po S8)
Zaakceptowane przez usera 2026-12-31. Nie jest warunkiem wydania instalatora.
- **Po co:** źródło zapasowe, gdy nie działa COCO. Kolejność w programie: COCO → zastępcy z COCO →
  Open Images (też z zastępcami) → kopia 5000 zdjęć z GitHuba (S8).
- **Źródło (sprawdzone 2026-12-31 na jednym zdjęciu, bez logowania):**
  `https://open-images-dataset.s3.amazonaws.com/<podzbiór>/<ImageID>.jpg`; spis z autorem, licencją
  i stroną: `https://storage.googleapis.com/openimages/2018_04/<podzbiór>/<podzbiór>-images-with-rotation.csv`
  (sprawdzony tylko `validation`). Obejrzane wpisy: CC BY 2.0; sprawdzić licencję w całej puli.
- Kolumna `Rotation`: część zdjęć może wymagać obrotu.
- COCO i Open Images leżą u Amazona (osobne zasoby): awarii całego Amazona to nie obejmuje.
- **Budowa:** próbka ok. 50 tys. zdjęć (szacunkowo 4-5 GB), cechy 5x5 LAB, dobór jak w `build_photo_packs.py`.
- **Przy okazji zmierzyć** fiolet, róż i turkus; jeśli lepsze, dołożyć te zdjęcia do zwykłych pakietów.
- **Gotowe, gdy:** przy zablokowanym adresie COCO program sam pobiera pakiet z Open Images,
  a `LICENCES.csv` ma autorów i licencje.

## Czeka na usera
- **Przypomnieć po S7:** Google Search Console (tag HTML). Backlinki i posty dopiero po S8.

## README jako wizytówka (zaakceptowane i wdrożone 2026-12-30, punkty 1-6)

Wersje EN, PL, DE, ES mają ten sam układ i obrazy bez napisów; zmiany wprowadzać we wszystkich czterech.
1. Góra strony: jedno zdanie prostym językiem, jedno duże zdjęcie „z daleka / z bliska”, trzy przyciski (galeria, pobierz, szybki start), 4 znaczki zamiast 8.
2. Sekcja „Co możesz z tym zrobić” zaraz pod zdjęciem (prezent, plakat z liter, grafika na stronę), bez żargonu.
3. „Jak to działa w 30 sekund”: trzy obrazki.
4. Plansza 49 kształtów zamiast samej tabeli nazw.
5. Dla programistów: krótka sekcja „Pod maską” z 4 rozwiązaniami i liczbami, szczegóły (CLI, konfiguracja, struktura, wydajność) do `docs/`.
6. Galeria z jednego zdjęcia (S7), nowe nagranie GUI z motywami i podglądem.
7. Po S8: przycisk „Pobierz dla Windows”, wydanie na GitHubie, nowy opis repo bez „cKDTree”.

### Po porównaniu z popularnymi repozytoriami (zaakceptowane 2026-12-31)
- [x] Szybki start na 25% strony (było 63%), wymagania sprzętowe, rozmiar pobierania, „Dlaczego Neural-Mosaic?”,
  opisy obrazków, Linux w planach.
- **Osobno:** animacja przybliżania (cała papuga → kafle → jedno zdjęcie) zamiast trzech obrazków w „Step closer”;
  nowe nagranie programu: zdjęcie → kształt → gotowa mozaika (obecne: 21 klatek na 24 s).
- **Przy wydaniu S8:** przycisk pobierania pod głównym obrazem, wymagania bez Pythona, zmierzony czas pobrania
  pakietu zamiast „ok. 5 minut”, zaproszenie „pokaż swoją mozaikę” (GitHub Discussions), szablon zgłoszenia błędu.
- **Nie kopiować:** ścian znaczków, sponsorów nad opisem, długich list nowości i funkcji, licznika gwiazdek przy małej liczbie.
