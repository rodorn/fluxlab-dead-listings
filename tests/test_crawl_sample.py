"""Test integracyjny: crawl calego zestawu PRZYKLAD i weryfikacja raportu."""

from pathlib import Path

import pytest

from fluxlab_dead_listings.crawler import crawl
from fluxlab_dead_listings.fetcher import SampleFetcher

MANIFEST = Path(__file__).parent / "sample" / "site.json"


@pytest.fixture
def report():
    fetcher = SampleFetcher(MANIFEST)
    return crawl(fetcher, fetcher.base_url, sitemap_url=fetcher.sitemap_url)


def test_detects_dead_offers(report):
    dead = {u.url for u in report.dead_offers}
    assert "https://komis-przyklad.pl/oferta/bmw-320d-2019-222" in dead
    assert "https://komis-przyklad.pl/oferta/vw-golf-2017-333" in dead
    assert "https://komis-przyklad.pl/oferta/ford-focus-2015-666" in dead
    assert report.dead_offers_count == 3


def test_redirect_not_counted_as_dead(report):
    dead = {u.url for u in report.dead_offers}
    assert "https://komis-przyklad.pl/oferta/opel-astra-2016-555" not in dead
    assert report.redirects_ok >= 1


def test_orphan_links_detected(report):
    orphans = {o.dead_url for o in report.orphan_links}
    # bmw i vw sa zalinkowane ze zdrowych stron, ford tylko w sitemap
    assert "https://komis-przyklad.pl/oferta/bmw-320d-2019-222" in orphans
    assert "https://komis-przyklad.pl/oferta/vw-golf-2017-333" in orphans


def test_sitemap_dead_and_dupes(report):
    assert "https://komis-przyklad.pl/oferta/ford-focus-2015-666" in report.sitemap_dead
    assert "https://komis-przyklad.pl/oferta/audi-a4-2018-111" in report.sitemap_dupes


def test_sitemap_missing_offer(report):
    # skoda jest zyjaca oferta zalinkowana z listingu, ale nie ma jej w sitemap
    assert (
        "https://komis-przyklad.pl/oferta/skoda-octavia-2019-777"
        in report.sitemap_missing_offers
    )


def test_redirect_rules_generated(report):
    sources = {r.source for r in report.redirect_rules}
    assert "/oferta/bmw-320d-2019-222" in sources
    assert "/oferta/vw-golf-2017-333" in sources
    assert "/oferta/ford-focus-2015-666" in sources
    # cel powinien byc zyjacym listingiem /oferty/
    for r in report.redirect_rules:
        assert r.target == "/oferty/"


def test_live_url_list_populated(report):
    assert "https://komis-przyklad.pl/oferty/" in report.live_url_list
    assert "https://komis-przyklad.pl/oferta/audi-a4-2018-111" in report.live_url_list
