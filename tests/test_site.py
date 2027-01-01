"""The project page: the same content and working links in every language."""
import re
from pathlib import Path
from xml.etree import ElementTree

import pytest

from src.engine_smart import shape_names

DOCS = Path(__file__).resolve().parent.parent / "docs"
BASE = "https://piotr1686.github.io/Neural-Mosaic/"
PAGES = {"en": "", "pl": "pl/", "de": "de/", "es": "es/"}


def _html(code):
    return (DOCS / PAGES[code] / "index.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("code", PAGES)
def test_page_matches_the_program_and_its_translations(code):
    html = _html(code)
    chips = html[html.index('class="chips"'):]
    chips = chips[:chips.index("</ul>")]
    assert re.findall(r"<li>(\w+)</li>", chips) == shape_names()
    assert f"<h2>{len(shape_names())} " in html
    # Same structure: nothing was added or dropped in one language only.
    tags, english = (re.findall(r"<(h[123]|section|figure|pre|li)\b", h)
                     for h in (html, _html("en")))
    assert tags == english


@pytest.mark.parametrize("code", PAGES)
def test_page_names_itself_and_the_other_languages(code):
    html = _html(code)
    assert f'<html lang="{code}">' in html
    assert f'rel="canonical" href="{BASE}{PAGES[code]}"' in html
    for other, folder in PAGES.items():
        assert f'hreflang="{other}" href="{BASE}{folder}"' in html


@pytest.mark.parametrize("page", sorted(DOCS.rglob("*.html")),
                         ids=lambda p: p.relative_to(DOCS).as_posix())
def test_local_links_lead_somewhere(page):
    html = page.read_text(encoding="utf-8")
    for link in re.findall(r'(?:href|src)="([^"]*)"', html):
        if re.match(r"[a-z]+:|//", link):
            continue
        name, _, anchor = link.partition("#")
        target = page.parent / name if name else page
        target = target / "index.html" if target.is_dir() else target
        assert target.is_file(), link
        if anchor:
            assert f'id="{anchor}"' in target.read_text(encoding="utf-8"), link


def test_sitemap_lists_every_language():
    places = [e.text for e in ElementTree.parse(DOCS / "sitemap.xml").iter()
              if e.tag.endswith("}loc")]
    assert {BASE + folder for folder in PAGES.values()} <= set(places)
    for place in places:
        target = DOCS / place[len(BASE):]
        assert (target / "index.html" if target.is_dir() else target).is_file()
