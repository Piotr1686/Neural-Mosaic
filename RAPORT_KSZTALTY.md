# Audyt 49 kształtów (S6)

**Data:** 2026-12-28. Raport opisuje stan po S5; w kodzie nic nie zmieniono.

## Wniosek
Nie ma kształtu zepsutego na tyle, żeby go usuwać. Są za to dwa błędy i jedno ustawienie,
których poprawa daje widoczny zysk. Wszystkie trzy sprawdzono na kopii silnika.

| Nr | Problem | Kształty | Propozycja | Zmierzony efekt |
|---|---|---|---|---|
| **P1** | Czarne kreski na szwach | dragon, koch_island, koch_snowflake, 3x puzzle, gosper, girih | bez ramek: tło ze zdjęcia zamiast czerni | czarne kreski znikają; dE dragon 5,1 -> 4,9 |
| **P2** | Kolor z niewłaściwego miejsca | hexagon_romb | usunąć podwójne przesunięcie próbki | dE 6,3 -> 5,0 |
| **P3** | To samo zdjęcie blisko siebie | wszystkie | promień zakazu 1,5 -> 3,5 kafla | square 9,7% -> 0,2%, scales 13,0% -> 0%; dE rośnie o mniej niż 0,1 |
| **P4** | Odpryski na brzegu kadru | voronoi, pebbles, phyllotaxis, 4x sunflower | nie zmniejszać zdjęcia do obciętej komórki | niesprawdzone; 20-38 kafli na obraz |
| **P5** | Kształty podobne do siebie | phyllotaxis, 4x sunflower | decyzja usera: zostawić lub usunąć część | ocena wzrokowa, bez pomiaru |

### P1 - czarne kreski
Kafel jest powiększany o 2% względem środka, żeby zakryć szew. Przy poszarpanym brzegu część
krawędzi przesuwa się wtedy do wewnątrz i odsłania czarne tło. Obraz przed i po:
`output/audyt_s6/szwy_przed_po.png`. Przy `Gap` tło musi zostać czarne.

### P2 - hexagon_romb
Potwierdza podejrzenie z S2: silnik przesuwa próbkę o 1/4 kafla, a maska romba jest już
przesunięta. Po usunięciu dE p95 spada też z 14,4 do 11,1.

### P3 - powtórzenia
Miara: odsetek kafli, które mają to samo zdjęcie wśród 24 najbliższych. Wartości w tabeli
pochodzą z pełnej biblioteki (454 757 kafli). Przy mniejszej bibliotece (60 tys.) efekt jest
podobny (square 25% -> 0,9%), ale kosztuje więcej koloru (dE +0,3). Dosypanie zdjęć nieba
nadal pomoże, lecz nie jest warunkiem.

### Koszt wdrożenia
P1 i P3 zmieniają piksele prawie wszystkich kształtów, więc wymagają regeneracji goldenów,
także `square` (P3). P2 dotyczy jednego kształtu. Najlepiej zrobić P1-P3 razem i **przed S7**,
bo galeria i tak ma być renderowana od nowa.

## Kształty
- **Pole:** średnie pole kafla względem kwadratu o boku kafla.
- **Zdjęcie %:** jaka część prostokąta zdjęcia jest widoczna przez maskę.
- **Szwy %:** piksele, przez które prześwituje czarne tło (do ok. 1% niewidoczne).
- **dE:** mediana różnicy koloru kafla względem oryginału, im mniej, tym lepiej.
  Małe kafle mają z natury wyższe dE.

| Kształt | Pole | Zdjęcie % | Szwy % | dE | Plusy | Wady | Propozycja |
|---|---|---|---|---|---|---|---|
| `ammann_beenker` | 1,00 | 66 | 0,0 | 5,4 | kwadraty i romby, zdjęcia czytelne, aperiodyczny | - | bez zmian |
| `braid` | 1,00 | 100 | 0,0 | 5,5 | pełne prostokąty 2:1, zero strat na masce | bez ramek splot słabo widać | pokazywać z ramkami |
| `brick_wall` | 0,49 | 100 | 0,0 | 5,9 | zdjęcia w całości, brak szwów | kafle niskie (0,5 pola) | bez zmian |
| `cairo` | 1,00 | 69 | 0,0 | 5,1 | zwarte pięciokąty, wzór czytelny bez ramek | - | bez zmian |
| `dragon` | 1,00 | 47 | 8,2 | 5,1 | unikalny brzeg fraktalny | czarne kreski na szwach (8,2% pikseli); zdjęcia poszarpane | P1; polecać większy kafel |
| `escher_hex` | 1,00 | 57 | 0,4 | 4,9 | wyraźny, zazębiony brzeg | - | bez zmian |
| `floret` | 1,01 | 66 | 0,0 | 4,9 | zwarte pięciokąty, dobry kolor | - | bez zmian |
| `gereh` | 1,00 | 53 | 0,1 | 5,1 | gwiazdy z jednego wzoru, kwadraty dają oddech | gwiazdy słabo widać bez ramek | pokazywać z ramkami |
| `girih` | 0,54 | 52 | 0,5 | 5,2 | bogaty wzór islamski, mało powtórzeń | pojedyncze czarne piksele na szwach | P1 |
| `gosper` | 1,00 | 64 | 0,6 | 5,0 | miękki fraktal, zdjęcia nadal czytelne | pojedyncze czarne piksele na szwach | P1 |
| `hexagon` | 0,87 | 75 | 0,1 | 5,3 | klasyk, zdjęcia bardzo czytelne | - | bez zmian |
| `hexagon_romb` | 0,29 | 61 | 2,5 | 6,3 | efekt sześcianów 3D | kolor pobierany z miejsca przesuniętego o 1/4 kafla | P2 (błąd) |
| `kites` | 0,43 | 61 | 0,0 | 5,3 | zero szwów, 3 poziomy ramek | kafle małe (0,43 pola) | bez zmian |
| `koch_island` | 1,00 | 38 | 7,7 | 4,8 | unikalny brzeg | czarne kreski na szwach (7,7%); zdjęcia poszarpane | P1; polecać większy kafel |
| `koch_snowflake` | 0,56 | 59 | 4,7 | 5,1 | najbardziej efektowny fraktal | czarne kropki na szwach (4,7%); ramki w 16K bardzo wolne | P1 |
| `moire` | 1,01 | 96 | 0,0 | 5,3 | falująca siatka, zdjęcia prawie w całości | efekt subtelny, z bliska jak square | bez zmian |
| `nautilus` | 1,07 | 56 | 0,1 | 5,0 | spirala, rosnące kafle | przy brzegu kafle do 3x większe | bez zmian |
| `pebbles` | 0,89 | 60 | 0,3 | 5,0 | naturalna zmienność wielkości | odpryski na brzegu kadru | P4 |
| `penrose` | 0,98 | 56 | 0,1 | 5,0 | aperiodyczny, od S5 trzy poziomy ramek | - | bez zmian |
| `penrose_p2` | 1,00 | 49 | 0,2 | 5,0 | latawce i strzałki, wyraźnie inny niż penrose | strzałki tną zdjęcia; brak grup | bez zmian |
| `phyllotaxis` | 0,98 | 69 | 0,1 | 5,1 | naturalna spirala | bez ramek trudny do odróżnienia od sunflower_soft; odpryski | P4, P5 |
| `pinwheel` | 0,86 | 47 | 0,7 | 5,1 | dynamiczne, ostre trójkąty | wąskie kafle, zdjęcia mocno przycięte | bez zmian |
| `poincare` | 0,38 | 60 | 0,7 | 5,7 | efekt głębi, trzy poziomy ramek | część kafli bardzo mała | bez zmian |
| `puzzle_classic` | 1,00 | 61 | 1,2 | 4,9 | natychmiast rozpoznawalny | ciemne piksele przy wypustkach (1,2%) | P1 |
| `puzzle_hex` | 1,00 | 64 | 1,2 | 4,8 | puzzle na sześciokątach | ciemne piksele przy wypustkach (1,2%) | P1 |
| `puzzle_ribbon` | 1,00 | 55 | 1,3 | 4,9 | falujące puzzle | ciemne piksele przy wypustkach (1,3%) | P1 |
| `pythagorean` | 1,01 | 100 | 0,0 | 5,5 | dwa rozmiary kwadratów, zdjęcia w całości | - | bez zmian |
| `rectangle_3x1` | 0,33 | 100 | 0,0 | 6,5 | zdjęcia nieprzesłonięte | najgorszy kolor (dE 6,5): panoramiczny kadr z typowych zdjęć | bez zmian |
| `rhombitrihex` | 0,42 | 64 | 0,4 | 5,4 | trzy figury, mało powtórzeń | trójkąty małe | bez zmian |
| `romb` | 0,75 | 50 | 0,2 | 5,2 | prosty i czytelny | połowa zdjęcia obcięta maską | bez zmian |
| `rosette` | 0,99 | 45 | 0,1 | 5,2 | rozety 12-krotne, dobry kolor | wąskie płatki tną zdjęcia | bez zmian |
| `rosette_fractal` | 1,14 | 46 | 0,1 | 5,0 | wzór aloesu, dobry kolor | ostre trójkąty | bez zmian |
| `scales` | 1,00 | 50 | 0,0 | 4,7 | najlepszy kolor na kafel (dE 4,8), efektowny | - | kandydat do galerii |
| `sierpinski` | 1,03 | 50 | 0,0 | 4,9 | duże zdjęcia wśród małych | największe trójkąty mają 10x pole średnie i psują podobieństwo do zdjęcia | używać mniejszego kafla |
| `spectre` | 1,00 | 56 | 0,2 | 5,0 | prawdziwy monotyl aperiodyczny | zdjęcia nieregularnie przycięte | bez zmian |
| `square` | 1,00 | 100 | 0,0 | 5,5 | 100% zdjęcia, najszybszy | najmniej wyrazisty | bez zmian |
| `stagger_tri` | 1,00 | 50 | 0,0 | 4,9 | rzędy trójkątów z przesunięciem | bez ramek podobny do triangle | bez zmian |
| `sunflower_grande` | 0,78 | 69 | 0,2 | 5,1 | spirala z małym środkiem | podobny do pozostałych sunflower; odpryski | P4, P5 |
| `sunflower_grande_inverse` | 1,22 | 69 | 0,1 | 5,2 | duże kafle, czytelne zdjęcia | podobny do pozostałych sunflower; odpryski | P4, P5 |
| `sunflower_rings` | 0,97 | 67 | 0,1 | 5,2 | pierścienie | podobny do pozostałych sunflower; odpryski | P4, P5 |
| `sunflower_soft` | 0,98 | 69 | 0,1 | 5,0 | łagodna spirala | podobny do pozostałych sunflower; odpryski | P4, P5 |
| `triangle` | 0,43 | 50 | 0,9 | 5,2 | mocna geometria | połowa zdjęcia obcięta maską | bez zmian |
| `truchet` | 0,56 | 72 | 0,6 | 5,4 | płynne łuki | - | bez zmian |
| `truchet_hex` | 0,37 | 64 | 0,9 | 5,7 | łuki na sześciokątach, mało powtórzeń | część kafli mała | bez zmian |
| `trunc_hex` | 0,37 | 60 | 0,1 | 5,4 | efektowne dwunastokąty | 2/3 kafli to trójkąty ok. 15 px, zdjęć w nich nie widać | przyjąć jako ozdobnik |
| `trunc_square` | 0,61 | 67 | 0,0 | 5,1 | ośmiokąty, zdjęcia bardzo czytelne | - | kandydat do galerii |
| `voderberg` | 1,00 | 46 | 0,4 | 4,9 | spirala z wygiętych kafli, unikalny | wąskie kafle | bez zmian |
| `voronoi` | 0,94 | 65 | 0,1 | 5,0 | organiczny, każdy kafel inny | odpryski na brzegu | P4 |
| `weave` | 0,55 | 100 | 0,0 | 5,6 | złudzenie przeplotu, zdjęcia w całości | efekt słabnie bez ramek | pokazywać z ramkami |

## Jak mierzono
Zdjęcie testowe z S2 w 2880x2160, kafel 75 px, bez ramek. Tabela kształtów: losowe 60 tys.
kafli biblioteki. Szwy: render z biblioteką złożoną z jednego białego kafla. Plusy i wady
wzoru oceniono wzrokowo na wycinkach nieba i ulicy (`output/audyt_s6/mont_*.png`), na jednym
zdjęciu. Skrypty leżą w tym samym katalogu.
