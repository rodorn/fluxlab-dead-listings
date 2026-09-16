"""Parsowanie sitemap XML (indeksy i zwykle urlset) + wykrywanie duplikatow."""

from __future__ import annotations

import re
from xml.etree import ElementTree as ET


def parse_sitemap(xml: str) -> list[str]:
    """Zwraca liste loc-ow z sitemap. Obsluguje <urlset> i <sitemapindex>.

    Nie schodzi rekurencyjnie do pod-map (to robi crawler), zwraca same loc.
    Odporne na brak przestrzeni nazw dzieki lokalnemu dopasowaniu tagu.
    """
    if not xml or not xml.strip():
        return []
    locs: list[str] = []
    try:
        root = ET.fromstring(xml.strip())
    except ET.ParseError:
        # fallback: proste wyciagniecie <loc>...</loc>
        return [m.strip() for m in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml, re.S)]
    for el in root.iter():
        tag = el.tag.split("}")[-1]  # usun namespace
        if tag == "loc" and el.text:
            locs.append(el.text.strip())
    return locs


def find_duplicates(locs: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    for loc in locs:
        seen[loc] = seen.get(loc, 0) + 1
    return sorted(u for u, n in seen.items() if n > 1)


def build_clean_sitemap(live_urls: list[str]) -> str:
    """Buduje poprawiona sitemap XML zawierajaca wylacznie zyjace (200) URL-e."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    for url in sorted(dict.fromkeys(live_urls)):
        safe = url.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        lines.append(f"  <url>\n    <loc>{safe}</loc>\n  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"
