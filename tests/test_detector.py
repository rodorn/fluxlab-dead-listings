"""Testy klasyfikacji 404 vs 301 i rozpoznawania URL-i ofert."""

from fluxlab_dead_listings.detector import classify_status, is_offer_url
from fluxlab_dead_listings.models import UrlResult


def test_classify_404_is_dead():
    assert classify_status(404) == "dead"
    assert classify_status(410) == "dead"


def test_classify_301_is_permanent_redirect():
    assert classify_status(301) == "redirect_permanent"
    assert classify_status(308) == "redirect_permanent"


def test_classify_302_is_temporary():
    assert classify_status(302) == "redirect_temporary"


def test_classify_live_and_error():
    assert classify_status(200) == "live"
    assert classify_status(0) == "error"


def test_urlresult_flags():
    dead = UrlResult(url="https://x.pl/oferta/a-1", status=404)
    assert dead.is_dead and not dead.is_redirect and not dead.is_live
    red = UrlResult(url="https://x.pl/oferta/a-1", status=301)
    assert red.is_redirect and not red.is_dead
    live = UrlResult(url="https://x.pl/", status=200)
    assert live.is_live


def test_is_offer_url_positive():
    assert is_offer_url("https://x.pl/oferta/audi-a4-2018-111")
    assert is_offer_url("https://x.pl/oferty/audi/a4-123")
    assert is_offer_url("https://x.pl/samochody/bmw-320d-99999")
    assert is_offer_url("https://x.pl/inventory/vw-golf-12345")
    assert is_offer_url("https://x.pl/uzywane/audi/a4-2018-111")


def test_is_offer_url_negative():
    assert not is_offer_url("https://x.pl/")
    assert not is_offer_url("https://x.pl/kontakt")
    assert not is_offer_url("https://x.pl/oferty/")
    assert not is_offer_url("https://x.pl/o-nas")
