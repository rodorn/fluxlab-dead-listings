"""Heurystyki: rozpoznanie URL-a oferty, klasyfikacja 404 vs 301, osierocone linki."""

from __future__ import annotations

import re
from urllib.parse import urlparse

# Wzorce sciezek typowe dla kart pojedynczych ofert/pojazdow na stronach komisow.
OFFER_PATTERNS = [
    re.compile(r"/oferta[/-]", re.I),
    re.compile(r"/oferty/[^/]+/[^/]+", re.I),  # /oferty/marka/model-id
    re.compile(r"/ogloszeni[ae]/", re.I),
    re.compile(r"/pojazd[y]?/[^/]+", re.I),
    re.compile(r"/auto[/-][^/]+", re.I),
    re.compile(r"/samochod[y]?/[^/]+", re.I),
    re.compile(r"/inventory/[^/]+", re.I),
    re.compile(r"/vehicle[s]?/[^/]+", re.I),
    re.compile(r"/car[s]?/[^/]+", re.I),
    re.compile(r"/uzywane/[^/]+/[^/]+", re.I),
    re.compile(r"-\d{3,}(?:\.html)?/?$"),  # ...-123456 / ...-123456.html
]


def is_offer_url(url: str) -> bool:
    """Czy URL wyglada jak karta pojedynczej oferty (a nie listing/kategoria)."""
    path = urlparse(url).path
    if path in ("", "/"):
        return False
    return any(p.search(path) for p in OFFER_PATTERNS)


def classify_status(status: int) -> str:
    if status == 200:
        return "live"
    if status in (301, 308):
        return "redirect_permanent"
    if status in (302, 307):
        return "redirect_temporary"
    if status in (404, 410):
        return "dead"
    if status == 0:
        return "error"
    return "other"
