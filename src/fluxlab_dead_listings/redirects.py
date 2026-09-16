"""Generowanie mapy przekierowan 301: propozycja celu + eksport CSV/nginx/htaccess."""

from __future__ import annotations

import csv
import io
from urllib.parse import urlparse

from .models import RedirectRule, UrlResult


def _path(url: str) -> str:
    p = urlparse(url).path
    return p if p else "/"


def propose_target(dead_url: str, live_paths: set[str]) -> tuple[str, str]:
    """Proponuje sciezke docelowa 301 dla martwej karty.

    Strategia (od najlepszej): najblizszy zyjacy przodek w sciezce, potem
    zyjacy listing ofert, w ostatecznosci strona glowna.
    Zwraca (target_path, reason).
    """
    path = _path(dead_url).rstrip("/")
    segments = [s for s in path.split("/") if s]

    # 1. najblizszy zyjacy przodek (obcinamy kolejne segmenty)
    for i in range(len(segments) - 1, 0, -1):
        cand = "/" + "/".join(segments[:i]) + "/"
        cand_noslash = "/" + "/".join(segments[:i])
        if cand in live_paths or cand_noslash in live_paths:
            return (
                cand if cand in live_paths else cand_noslash,
                "zyjacy nadrzedny katalog (kategoria/listing)",
            )

    # 2. dowolny zyjacy listing ofert
    for lp in sorted(live_paths):
        if any(
            k in lp.lower()
            for k in (
                "/oferty",
                "/uzywane",
                "/inventory",
                "/samochody",
                "/pojazdy",
                "/ogloszenia",
            )
        ):
            return (lp, "zyjacy listing ofert")

    # 3. strona glowna
    return ("/", "brak lepszego celu, przekierowanie na strone glowna")


def build_redirect_rules(
    dead_offers: list[UrlResult], live_urls: list[str]
) -> list[RedirectRule]:
    live_paths = {_path(u) for u in live_urls}
    live_paths.add("/")
    rules: list[RedirectRule] = []
    for item in dead_offers:
        src = _path(item.url)
        target, reason = propose_target(item.url, live_paths)
        if src == target:
            continue
        rules.append(RedirectRule(source=src, target=target, reason=reason))
    return rules


def to_csv(rules: list[RedirectRule]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["source_path", "target_path", "http_code", "uzasadnienie"])
    for r in rules:
        writer.writerow([r.source, r.target, "301", r.reason])
    return buf.getvalue()


def to_nginx(rules: list[RedirectRule]) -> str:
    lines = [
        "# Reguly przekierowan 301 wygenerowane przez FluxLab Dead Listings.",
        "# Wklej do bloku server { ... } w konfiguracji nginx, potem: nginx -t && systemctl reload nginx",
        "",
    ]
    for r in rules:
        lines.append(f"location = {r.source} {{ return 301 {r.target}; }}")
    return "\n".join(lines) + "\n"


def to_htaccess(rules: list[RedirectRule]) -> str:
    lines = [
        "# Reguly przekierowan 301 wygenerowane przez FluxLab Dead Listings.",
        "# Wklej do pliku .htaccess w katalogu glownym (Apache, mod_alias).",
        "",
    ]
    for r in rules:
        lines.append(f"Redirect 301 {r.source} {r.target}")
    return "\n".join(lines) + "\n"
