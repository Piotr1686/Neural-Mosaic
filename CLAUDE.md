# CLAUDE.md — Neural-Mosaic

## Kontekst projektu
- **Projekt:** Neural-Mosaic — aplikacja desktopowa generująca fotomozaiki do rozdzielczości 16K z tysięcy obrazów lub glifów typograficznych
- **Typ:** Desktop App + AI/ML
- **Stack:** Python 3.10 (conda), torch 2.5.1, customtkinter 5.2.2, transformers 4.57.3, opencv-python 4.12, pillow 11.1.0, scikit-learn 1.7.2, scipy 1.15.3, numpy 2.0.1
- **Środowisko:** Windows 11, Miniconda (Python 3.10), VS Code
- **Cel bieżący:** Dopracowanie SmartEngine (5×5 LAB color features + cKDTree) — budowa biblioteki kafelków i przygotowanie do kolejnych faz; typo engine enhancements (font groups, color modes) zostały ukończone w poprzednich commitach

## Zasady pracy
- Przed decyzją architektoniczną sprawdź indeks w MEMORY.md i właściwy plik z `memory/`; nie duplikuj opisanych tam rozwiązań
- Przy każdej nowej sesji: zacznij od /start
- Przy zakończeniu sesji: zawsze wywołaj /end
- W trakcie dłuższej pracy rób checkpointy przez /save
- Język komunikacji: polski (chyba że user napisze po angielsku)

## Konwencje projektu
- **Zawsze pisz pełne pliki** — nigdy nie używaj `# rest unchanged` ani częściowych edycji
- `pathlib.Path` wszędzie — bez raw string paths
- `logging.getLogger(__name__)` we wszystkich modułach; `logging.basicConfig` tylko w entry points
- `os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"` musi być ustawione przed importami torch w entry points
- Nazewnictwo plików: snake_case
- Styl commitów: conventional commits (`feat:`, `fix:`, `refactor:`, `docs:`, `chore:`)
- Brak dedykowanego lintera — stosuj styl PEP 8

## Architektura

**Entry point:** `src/gui.py` — customtkinter GUI z dwoma zakładkami:
- **Smart Photo Mosaic** — używa `SmartEngine`, wymaga `data/smart_index.pkl`
- **Symbol Mosaic (Typo)** — używa `TypoEngine`, wymaga `data/typo_index.pkl`

**Silniki:**
- `src/engine_smart.py` — color photo mosaic; dopasowanie przez siatkę 5×5 LAB (75-dim) + `cKDTree`; ładuje `data/smart_index.pkl`
- `src/engine_typo.py` — font/symbol mosaic; renderuje glify jako kafelki; ładuje `data/typo_index.pkl`
- `src/ai_core.py` — Singleton dla MiDaS DPT_Hybrid (depth estimation), lazy-loaded

**Indeksery** (uruchom przed pierwszym użyciem lub przez przyciski GUI):
```bash
python -m src.indexer_smart   # produkuje data/smart_index.pkl  (5x5 LAB features, 75-dim)
python -m src.indexer_typo    # produkuje data/typo_index.pkl   (font glyph analysis)
```

**Przepływ danych:**
- `Config` (`src/config.py`) — `@dataclass`, instancja `settings`, czyta z `.env`. Kluczowe pola: `TILE_SIZE=75`, `TARGET_SHORT_SIDE=18000`, `USE_CUDA=True`
- Biblioteka kafelków: `data/library_public/tiles/` lub `data/library_private/tiles/`
- Fonty: `assets/fonts/`

## Komendy

```bash
# Uruchom GUI (customtkinter) — jedyny entry point
python -m src.gui

# Zbuduj dataset kafelków (async downloader)
python -m src.fast_downloader

# Uruchom testy
pytest tests/

# Pojedynczy test
pytest tests/test_processor.py::test_cuda_availability
```

## Pamięć projektu
- `last_session.md` — stan ostatniej sesji i następny krok.
- `MEMORY.md` — krótki (do 10 KB): obowiązujące decyzje, TODO, odrzucone pomysły i indeks tematów.
- `memory/<temat>.md` — szczegóły, uzasadnienia i pomiary; czytane na żądanie.
- `MEMORY.archive.md`, `last_session.archive.md` — historia sprzed zmiany układu; tylko wyszukiwanie po haśle.

Zasady:
- **Zanim zmienisz obszar z indeksu lub podejmiesz decyzję architektoniczną, przeczytaj
  odpowiedni plik z `memory/`** albo przeszukaj ten katalog po haśle.
- Zanim zaproponujesz nowy kształt lub podejście, sprawdź „Odrzucone podejścia” w MEMORY.md.
- Nowy wpis: szczegóły z datą [YYYY-MM-DD] do pliku tematu, a do MEMORY.md jedna linia
  z hasłami, po których da się go rozpoznać.
- Decyzja nieaktualna → w pliku tematu oznacz ją „ZASTĄPIONA [data]”, a linię w MEMORY.md popraw.
- Wiedzę o projekcie zapisuj tutaj, a nie w automatycznej pamięci Claude (`~/.claude`).
- Nie zapisuj pamięci w `docs/`: to publiczna strona GitHub Pages.

## Kontrole przy audycie (`/recover`, `/end`)
- Zmieniony kod → zaproponuj `pytest tests/`; brak lintera, więc PEP 8 sprawdź wzrokowo.
- Edytowane pliki są pełne (żadnych `# rest unchanged`).
- Zmiany w `engine_smart.py`/`engine_typo.py` mogą unieważnić indeksy `data/*_index.pkl`
  (wymagana przebudowa przez `indexer_smart`/`indexer_typo`).
- Zmiany w `config.py`/`.env.example` mogą wymagać aktualizacji konfiguracji.

## Komendy dostępne w tym projekcie
| Komenda    | Kiedy używać                        | Co robi                                          |
|------------|-------------------------------------|--------------------------------------------------|
| `/start`   | Na początku każdej sesji            | Czyta last_session.md + krótki MEMORY.md; sanity-check |
| `/save`    | Checkpoint w trakcie pracy          | Aktualizuje last_session.md (sesja trwa)         |
| `/recover` | Przed /end lub po chaotycznej pracy | Audyt zmian od punktu odniesienia; lista napraw  |
| `/end`     | Na końcu sesji                      | Audyt → zgoda → commit → pamięć → stan sesji     |
| `/status`  | Szybki podgląd (bez modyfikacji)    | Wyświetla aktualny stan z last_session.md        |

### Komendy model routing (pakiet `MODEL_ROUTING.md`)
HIGH = `claude-opus-4-8`, LOW = `claude-sonnet-4-6`. Pełne reguły: `MODEL_ROUTING.md`.
- `/route <opis>` — klasyfikacja zadania bez wykonania (Haiku, grosze)
- `/architect`, `/deep-debug`, `/code-audit` — wymuszają HIGH
- `/quick`, `/explain`, `/sonnet` — wymuszają LOW
- `/opus`, `/sonnet` — jawne przełączenie z uzasadnieniem

### Komendy projektowe (specyficzne dla Neural-Mosaic)
- `/checkpoint` — szybki checkpoint stanu
- `/debug-vram` — diagnostyka zużycia VRAM (OOM, fragmentacja)
- `/test` — uruchomienie pakietu testów
- `/new-project` — bootstrap nowego projektu

## Sprzęt / Ograniczenia
- **GPU:** RTX 3050 Laptop 4GB VRAM — nie ładuj modeli >3.5GB w FP16
- **CPU:** i5-12500H
- **RAM:** 32GB DDR4
- **Profil obliczeniowy (CV, brak LLM):** MiDaS DPT_Hybrid FP16 jako singleton
  (lazy-load przez `ai_core.py`); dopasowanie kafelków 5×5 LAB (75-dim) + `cKDTree`
  na CPU. `torch.cuda.empty_cache()` po inferencji depth. CPU offload dla warstw
  nie mieszczących się w VRAM.

## Struktura katalogów (wykryta)
```
Neural-Mosaic/
├── assets/          # przykłady, fonty
├── data/            # biblioteki kafelków, indeksy .pkl
├── input/           # obrazy wejściowe
├── logs/            # pliki logów
├── output/          # wygenerowane mozaiki
├── src/             # cały kod źródłowy
│   ├── gui.py
│   ├── engine_smart.py
│   ├── engine_typo.py
│   ├── ai_core.py
│   ├── config.py
│   ├── indexer_smart.py
│   ├── indexer_typo.py
│   └── fast_downloader.py
└── tests/           # pytest
```
