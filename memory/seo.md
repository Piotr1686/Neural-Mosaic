# Widoczność w Google i strona docs/

> Szczegóły czytane na żądanie; indeks: `MEMORY.md`. Wpisy przeniesione dosłownie 2026-12-29,
> więc odwołania do sekcji („Rozwiązane problemy”, „TODO”) dotyczą dawnego układu MEMORY.md.

<!-- dawna sekcja: Aktywne TODO (długoterminowe) -->
[2026-08-15] **Widoczność w Google — `docs/` przebudowane, reszta po stronie usera (`PLAN_SEO.md`)**
- Zweryfikowane empirycznie: repo nie wychodzi w wyszukiwaniu. Przyczyny wg wagi: brak backlinków (~80%), strona Pages była samą aplikacją OSD (zero tekstu do indeksacji), osierocone `posts/*.md`, brak sitemapy i zgłoszenia w GSC.
- Zrobione: `index.html` = strona lądowania z prozą + pełny head (canonical/OG/JSON-LD); przeglądarka OSD → **`viewer.html`** (adres główny NIE jest już przeglądarką — linki w README EN+PL przestawione); wpisy jako HTML z `hreflang`; `sitemap.xml`; `style.css`; `img/` z `og-cover.jpg`.
- **PUŁAPKA:** `docs/robots.txt` leży pod `/Neural-Mosaic/robots.txt`, a roboty czytają wyłącznie `piotr1686.github.io/robots.txt` ⇒ **jest ignorowany**. Nic na tym nie tracimy (domyślnie i tak wszystko dozwolone), ale nie liczyć na dyrektywy z tego pliku.
- Przy okazji domknięty backlog: tabela kształtów w README EN+PL (9 pozycji przy rejestrze 50) → sekcja „Tile shapes"/„Kształty kafelków", 5 rodzin, 12+15+6+6+11=50.
- Zostało dla usera: weryfikacja Google Search Console plikiem HTML (dla `github.io` metoda DNS niemożliwa), zgłoszenie sitemapy, backlinki (gotowe teksty Show HN / r/generative / r/Python / dev.to w `PLAN_SEO.md` — **nic nie opublikowane**).

[2026-12-31] **Główny obraz README i strony** (wybór usera, wersja 4a): `spectre` 16K, fuga medium `calligraphy`, domieszka 0,15, lupa na krawędzi dzioba: punkt (.215, .815), 500 px mozaiki. README: `src/tools/make_readme_images.py`. `docs/img/` (hero, og-cover, ex-*) robione ręcznie tą samą funkcją `loupe`, więc przy zmianie odświeżyć osobno.
