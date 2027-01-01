<p align="center">
  <img src="assets/icon/logo.png" width="130" alt="Logo Neural-Mosaic: kafelek spectre złożony z małych, kolorowych spectre" />
</p>

<h1 align="center">Neural-Mosaic</h1>

<p align="center"><a href="README.md">English</a> · <strong>Polski</strong> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a></p>

**Zamień zdjęcie w obraz złożony z tysięcy innych zdjęć.** Albo z liter, hieroglifów i emoji. Darmowy program na Windows: bez konta, bez karty graficznej, a Twoje zdjęcia zostają na Twoim komputerze.

<p align="center">
  <img src="assets/readme/hero.jpg" width="100%" alt="Papuga złożona z tysięcy zdjęć, z lupą pokazującą pojedyncze zdjęcia" />
</p>
<p align="center"><em>Jedna papuga, tysiące zdjęć. Pod lupą widać, że każdy kawałek to osobne zdjęcie, wycięte w kształt kafelka <em>spectre</em>.</em></p>

<p align="center">
  <a href="https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1"><strong>⬇️ Pobierz dla Windows</strong></a> &nbsp;·&nbsp;
  <a href="https://piotr1686.github.io/Neural-Mosaic/viewer.html"><strong>🔍 Przybliż mozaikę 16K</strong></a> &nbsp;·&nbsp;
  <a href="#szybki-start"><strong>🚀 Szybki start</strong></a> &nbsp;·&nbsp;
  <a href="#47-kształtów-kafelków"><strong>🔷 Wszystkie 47 kształtów</strong></a>
</p>

<p align="center">
  <img src="https://github.com/Piotr1686/Neural-Mosaic/actions/workflows/ci.yml/badge.svg" alt="CI" />
  <img src="https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10–3.12" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT" />
</p>

## Co możesz z tym zrobić?

- 🎁 **Prezent.** Portret bliskiej osoby z jej własnych zdjęć: ślub, rocznica, pierwszy rok dziecka. Z daleka widać twarz, z bliska każdy kafelek to wspomnienie.
- 🖼️ **Duży wydruk.** Do 15 360 pikseli szerokości: 130 × 73 cm w jakości fotograficznej, dwa razy więcej jako plakat.
- 🔤 **Plakat z pisma.** Twarz narysowana chińskimi znakami, hieroglifami, pismem odręcznym albo emoji. Bez własnej kolekcji zdjęć.
- 🌐 **Obraz do przybliżania.** Program robi z mozaiki gotową stronę internetową, taką jak w [galerii na żywo](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

## Jak to działa, w 30 sekund

| <img src="assets/readme/step_photo.jpg" alt="Zdjęcie papugi" /> | <img src="assets/readme/step_library.jpg" alt="Siatka małych zdjęć z kolekcji" /> | <img src="assets/readme/step_mosaic.jpg" alt="Gotowa mozaika z papugą" /> |
|:---:|:---:|:---:|
| **1. Wybierasz zdjęcie** | **2. Program zna Twoją kolekcję**<br>własne zdjęcia albo gotowy pakiet, według kolorów w każdej części | **3. Każdy kafelek dostaje najlepiej pasujące zdjęcie**<br>i to samo nie pojawia się drugi raz w pobliżu |

## Szybki start

**Czego potrzebujesz**

- **Windows 11**, 64-bitowy. Windows 10 też powinien działać, ale nie był sprawdzany.
- **8 GB pamięci RAM**; 16 GB do mozaik 16K z bardzo dużej kolekcji.
- **Ok. 2 GB miejsca na dysku** z mniejszym pakietem zdjęć, 4,5 GB z większym.
- Python i karta graficzna nie są potrzebne. Internet tylko do pobrania programu i zdjęć.

**Instalacja i uruchomienie**

1. Otwórz [stronę pobierania](https://github.com/Piotr1686/Neural-Mosaic/releases/tag/v5.7.0-beta.1) i pobierz plik z końcówką `-Setup.exe` (115 MB).
2. Uruchom go. Program instaluje się tylko dla Twojego konta i nie wymaga praw administratora.
3. Windows może pokazać *„System Windows ochronił ten komputer”*, bo program nie ma płatnego podpisu. Kliknij **Więcej informacji**, a potem **Uruchom mimo to**.

Nie chcesz instalować? Plik `-portable.zip` z tej samej strony działa z dowolnego folderu. Przyda się też, gdy antywirus wstrzyma nowy instalator na czas analizy. To pierwsza wersja beta instalatora: jeśli coś nie zadziała, [daj mi znać](https://github.com/Piotr1686/Neural-Mosaic/issues).

<details>
<summary>Uruchomienie z kodu źródłowego (Python 3.10, 3.11 albo 3.12)</summary>

Wersja 3.13 i nowsze jeszcze nie działają. Pierwsze polecenie pobiera ok. 350 MB: program, fonty i galerię internetową.

```bash
git clone --depth 1 https://github.com/Piotr1686/Neural-Mosaic.git
cd Neural-Mosaic
pip install -r requirements.txt
python -m src.gui
```

</details>

Potem w programie:

1. Kliknij **Pakiet zdjęć: 5 000** i poczekaj na pobranie i indeks, ok. 5 minut przy szybkim łączu.
2. Kliknij **Wybierz zdjęcie** i wskaż swoje zdjęcie.
3. Wybierz **Kształt kafelka**; jego wzór pojawi się od razu. **Pokaż podgląd** pokaże w nim Twoje zdjęcie.
4. Wybierz folder zapisu i kliknij **UTWÓRZ MOZAIKĘ ZE ZDJĘĆ**.

**Mozaika tylko z własnych zdjęć:** kliknij **Dodaj własne zdjęcia…** albo **Dodaj cały folder zdjęć…**, potem **Utwórz / odśwież indeks**, a w polu **Zdjęcia w mozaice** wybierz **Tylko moje zdjęcia**. Program przechowuje mniejsze kopie i nie zmienia oryginałów. Najlepiej dodać kilka tysięcy zdjęć; przy mniejszej liczbie te same częściej się powtarzają.

Program działa po polsku, angielsku, niemiecku i hiszpańsku (*Wygląd i język…*). Ok. 60% zdjęć w pakietach ma licencję **niekomercyjną**; jeśli chcesz sprzedawać wynik, zaznacz **Tylko wolne licencje**. [Więcej o zdjęciach i licencjach](docs/GUIDE.pl.md#budowanie-biblioteki-kafelków).

<p align="center">
  <img src="assets/demo.gif" width="90%" alt="Program w działaniu: wybór kształtu, ramek, podgląd, motyw i język" />
</p>

## Dlaczego Neural-Mosaic?

- **Nie tylko kwadraty.** 47 kształtów kafelków, od sześciokątów i puzzli po układy Penrose'a i spectre.
- **Dwa programy w jednym.** Mozaiki ze zdjęć oraz obrazy z liter, symboli i pism starożytnych.
- **Twoje zdjęcia zostają u Ciebie.** Wszystko liczy Twój komputer, bez konta i bez abonamentu.
- **Darmowy i otwarty.** Bez znaku wodnego i bez płatnej wersji; kod na licencji MIT.

## Jedno zdjęcie, wiele mozaik

Za każdym razem ta sama papuga; zmienia się tylko kształt kafelków. Lupa pokazuje prawdziwe zdjęcia.

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_square.jpg" alt="square: klasyka" /><br><sub><code>square</code>: klasyka</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_hexagon.jpg" alt="hexagon, obrysowane kwiaty po siedem" /><br><sub><code>hexagon</code>, obrysowane kwiaty po siedem</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_kites.jpg" alt="kites: sześć w każdym sześciokącie" /><br><sub><code>kites</code>: sześć w każdym sześciokącie</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_penrose.jpg" alt="penrose: nigdy nie układa się w powtarzalny wzór" /><br><sub><code>penrose</code>: nigdy nie układa się w powtarzalny wzór</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_girih.jpg" alt="girih: średniowieczny ornament islamski" /><br><sub><code>girih</code>: średniowieczny ornament islamski</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_sunflower_grande.jpg" alt="sunflower_grande: spirala słonecznika" /><br><sub><code>sunflower_grande</code>: spirala słonecznika</sub></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="assets/readme/mosaic_voronoi.jpg" alt="voronoi: jak spękana ziemia" /><br><sub><code>voronoi</code>: jak spękana ziemia</sub></td>
    <td width="50%" align="center"><img src="assets/readme/mosaic_puzzle_classic.jpg" alt="puzzle_classic: układanka" /><br><sub><code>puzzle_classic</code>: układanka</sub></td>
  </tr>
</table>

### Podejdź bliżej

| <img src="assets/readme/spectre_far.jpg" alt="Cała mozaika z papugą" /> | <img src="assets/readme/spectre_near.jpg" alt="Bliżej: widać obrysy kafelków" /> | <img src="assets/readme/spectre_tiles.jpg" alt="Z bliska: każdy kafelek to osobne zdjęcie" /> |
|:---:|:---:|:---:|
| Cały obraz | Kilka kroków bliżej | Pojedyncze zdjęcia |

### Pozwól innym przybliżać

Mozaika 16K to jeden plik ok. 100 MB: wolno się otwiera i trudno go wysłać. **Eksport do przybliżania w przeglądarce (DZI)...** tnie ją na małe kawałki, jak mapę internetową, więc przeglądarka wczytuje tylko to, co widać na ekranie. Przybliżasz płynnie od całego portretu do pojedynczego zdjęcia: [wypróbuj w galerii](https://piotr1686.github.io/Neural-Mosaic/viewer.html).

1. Kliknij **Eksport do przybliżania w przeglądarce (DZI)...**, wybierz gotową mozaikę i folder.
2. Kliknij dwukrotnie nowy plik `.html`. Otworzy się w przeglądarce, także bez internetu.
3. Aby pokazać mozaikę innym, umieść plik `.html` i folder `_files` obok siebie na dowolnym serwerze. [Jak opublikować ją za darmo](docs/GUIDE.pl.md#mozaika-do-przybliżania-dzi).

Przyda się na stronę ślubną lub rodzinną, do portfolio albo na duży ekran podczas uroczystości. Do druku użyj zwykłego pliku JPG lub PNG.

## Albo zbuduj go z pisma

Drugi silnik używa znaków zamiast zdjęć: gęste tworzą cienie, lekkie światła. W zestawie jest ponad 23 000 znaków w siedmiu grupach fontów.

<p align="center">
  <img src="assets/readme/symbols.jpg" width="90%" alt="Papuga z pism starożytnych, symboli i pisma odręcznego, każda ze zbliżeniem" />
</p>
<p align="center"><em>Po lewej cały obraz, po prawej znaki z bliska. Od góry: pisma starożytne w bieli na czerni, symbole, pismo odręczne.</em></p>

## 47 kształtów kafelków

Od zwykłych kwadratów po fraktale i spirale słonecznika. Każdy kształt można też zebrać w większe grupy i obrysować fugą w 12 stylach, od cienkiej linii po neon i pęknięcia wypełnione złotem.

<p align="center">
  <img src="assets/readme/shapes.png" width="100%" alt="Wszystkie 47 kształtów kafelków z nazwami" />
</p>

### Dlaczego spectre?

Większość fotomozaik leży na kwadratowej siatce, a oko wyłapuje jej rzędy i kolumny. **Spectre**, 14-boczny kafelek [opublikowany w 2023 roku](https://arxiv.org/abs/2305.17743), wypełnia płaszczyznę, nigdy nie układając się w regularnie powtarzalny wzór, więc siatka nie konkuruje z obrazem. Dlatego został znakiem tego projektu: logo to spectre złożony z mniejszych spectre. [Przeczytaj całą historię](docs/posts/aperiodic-monotile-mosaic.pl.md).

## Pod maską

Dla programistów: Python, NumPy i OpenCV, bez sieci neuronowej w silnikach. Cztery najciekawsze rozwiązania:

- **Każdy kafelek jest porównywany z całą biblioteką.** 455 000 zdjęć po 75 cech koloru, w jednym mnożeniu macierzy float32 na procesorze. Mozaika 16K powstaje na laptopie w 4,7 minuty.
- **Pamięć zmniejszona z 10 GB do 4 GB** w 16K bez zmiany ani jednego piksela: najpierw pomiar, potem poprawka pod niezmiennikiem. [Studium przypadku](docs/ENGINEERING.pl.md#inżynieria-wydajności--zejście-z-10-gb-do-4-gb-przy-16k).
- **Dokładne kafelkowania.** Układy Penrose'a, girih, hiperboliczne i spectre są obliczane, a nie rysowane; testy sprawdzają, że nie zostawiają dziur, a wszystkich 47 pilnują sumy kontrolne co do piksela.
- **Różnorodność bez złych kolorów.** Kara za powtórzenie zdjęcia działa tylko w stałym budżecie koloru, więc czyste niebo pozostaje czyste.

Ok. 1000 automatycznych testów. Bez chmury i bez telemetrii.

## Czytaj dalej

- [Przewodnik](docs/GUIDE.pl.md): wszystkie opcje, wiersz poleceń, rozmiary wydruku, rozwiązywanie problemów
- [Pod maską](docs/ENGINEERING.pl.md): algorytmy, wydajność, struktura projektu
- [Fotomozaiki na aperiodycznym monokafelku](docs/posts/aperiodic-monotile-mosaic.pl.md): historia spectre
- [Współpraca](CONTRIBUTING.md): jak pomóc, także tłumaczeniem (po angielsku)

## Co dalej

- Wersja dla Linuksa
- Własne kształty kafelków jako wtyczki

## Podziękowania

- [COCO](https://cocodataset.org/) i autorzy z serwisu Flickr, których zdjęcia wypełniają pakiety
- Smith, Myers, Kaplan i Goodman-Strauss za spectre ([artykuł](https://arxiv.org/abs/2305.17743)); `src/spectre_tiling.py` jest przeniesiony z [kodu Craiga S. Kaplana](https://cs.uwaterloo.ca/~csk/spectre/)
- [Google Noto Fonts](https://fonts.google.com/noto), [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [OpenSeadragon](https://openseadragon.github.io/), [Openverse](https://openverse.org/) i muzea z otwartymi zbiorami

---

Autor: **Piotr Łazowski** ([Piotr1686](https://github.com/Piotr1686)). [Licencja MIT](LICENSE): używaj, zmieniaj, buduj na tym. Dołączone fonty zachowują własne licencje (`assets/fonts/licenses/`).
