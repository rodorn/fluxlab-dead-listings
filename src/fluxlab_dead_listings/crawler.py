"""Crawler: laczy fetcher + sitemap + detektor i buduje AuditReport."""

from __future__ import annotations

from collections import defaultdict
from urllib.parse import urljoin, urlparse, urldefrag

from bs4 import BeautifulSoup

from .detector import is_offer_url
from .fetcher import same_host
from .models import AuditReport, OrphanLink, UrlResult
from .redirects import build_redirect_rules
from .sitemap import find_duplicates, parse_sitemap

SKIP_EXT = (
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".svg",
    ".css",
    ".js",
    ".pdf",
    ".zip",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".mp4",
    ".xml",
)


def _extract_links(base_url: str, page_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    out: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absu = urljoin(page_url, href)
        absu, _ = urldefrag(absu)
        if not absu.startswith(("http://", "https://")):
            continue
        if not same_host(base_url, absu):
            continue
        if urlparse(absu).path.lower().endswith(SKIP_EXT):
            continue
        out.append(absu)
    return out


def crawl(
    fetcher,
    base_url: str,
    sitemap_url: str | None = None,
    max_pages: int = 300,
    verbose: bool = False,
) -> AuditReport:
    base_url = base_url.rstrip("/") + "/"
    domain = urlparse(base_url).netloc

    # 1. sitemap
    sitemap_locs: list[str] = []
    if sitemap_url:
        sm = fetcher.fetch(sitemap_url)
        if sm.status == 200 and sm.html:
            sitemap_locs = parse_sitemap(sm.html)
    sitemap_set = set(sitemap_locs)
    sitemap_dupes = find_duplicates(sitemap_locs)

    # 2. BFS crawl zaczynajac od strony glownej + wszystkich loc z sitemap
    results: dict[str, UrlResult] = {}
    linked_from: dict[str, set[str]] = defaultdict(set)
    queue: list[str] = [base_url] + sitemap_locs
    seen: set[str] = set()

    def ensure(url: str) -> UrlResult:
        if url not in results:
            results[url] = UrlResult(
                url=url,
                status=-1,
                in_sitemap=url in sitemap_set,
                is_offer=is_offer_url(url),
            )
        return results[url]

    while queue and len(seen) < max_pages:
        url, _ = urldefrag(queue.pop(0))
        if url in seen:
            continue
        seen.add(url)
        res = ensure(url)
        fetched = fetcher.fetch(url)
        res.status = fetched.status
        res.location = fetched.location
        if verbose:
            print(f"[{fetched.status}] {url}")
        # kolejkuj cel przekierowania (do weryfikacji czy nie prowadzi w pustke)
        if (
            res.is_redirect
            and fetched.location
            and same_host(base_url, fetched.location)
        ):
            if fetched.location not in seen:
                queue.append(fetched.location)
            ensure(fetched.location)
        # parsuj linki tylko ze zdrowych stron HTML
        if fetched.status == 200 and fetched.html:
            for link in _extract_links(base_url, url, fetched.html):
                ensure(link)
                linked_from[link].add(url)
                if link not in seen:
                    queue.append(link)

    # dokoncz statusy dla URL-i tylko zalinkowanych (nie odwiedzonych w limicie)
    for url, res in list(results.items()):
        if res.status == -1:
            fetched = fetcher.fetch(url)
            res.status = fetched.status
            res.location = fetched.location

    for url, srcs in linked_from.items():
        if url in results:
            results[url].linked_from |= srcs

    # 3. agregacja raportu
    report = AuditReport(domain=domain, base_url=base_url)
    report.total_urls = len(results)
    report.sitemap_total = len(sitemap_locs)
    report.sitemap_dupes = sitemap_dupes

    live_urls: list[str] = []
    for url, res in results.items():
        if res.is_live:
            report.live_urls += 1
            live_urls.append(url)
        elif res.is_redirect:
            report.redirects_ok += 1
        elif res.is_dead:
            report.dead_urls.append(res)
            if res.is_offer:
                report.dead_offers.append(res)
            # link w pustke: martwy URL, do ktorego prowadza linki ze zdrowych stron
            if res.linked_from:
                report.orphan_links.append(
                    OrphanLink(dead_url=url, sources=sorted(res.linked_from))
                )

    # sitemap: martwe wpisy oraz brakujace oferty (zyjace oferty spoza sitemap)
    for loc in sitemap_set:
        r = results.get(loc)
        if r and r.is_dead:
            report.sitemap_dead.append(loc)
    for url, res in results.items():
        if res.is_live and res.is_offer and url not in sitemap_set and sitemap_locs:
            report.sitemap_missing_offers.append(url)
    report.sitemap_dead.sort()
    report.sitemap_missing_offers.sort()

    # 4. mapa 301 dla martwych ofert
    report.redirect_rules = build_redirect_rules(report.dead_offers, live_urls)

    report.live_url_list = sorted(live_urls)
    report.dead_urls.sort(key=lambda r: r.url)
    report.dead_offers.sort(key=lambda r: r.url)
    report.orphan_links.sort(key=lambda o: o.dead_url)
    return report
