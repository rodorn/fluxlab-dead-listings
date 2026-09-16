"""Modele danych wspoldzielone przez crawler, detektor i generatory."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Fetched:
    """Wynik pojedynczego zapytania HTTP (bez podazania za przekierowaniem)."""

    url: str
    status: int  # np. 200, 301, 404; 0 = blad sieci / brak odpowiedzi
    location: str | None = None  # cel przekierowania (Location) dla 3xx
    html: str | None = None  # tresc tylko dla odpowiedzi 200 typu text/html
    content_type: str = ""
    error: str | None = None


@dataclass
class UrlResult:
    """Zagregowany stan pojedynczego URL-a po crawlu."""

    url: str
    status: int
    location: str | None = None
    is_offer: bool = False
    in_sitemap: bool = False
    linked_from: set[str] = field(default_factory=set)

    @property
    def is_dead(self) -> bool:
        return self.status == 404 or self.status == 410

    @property
    def is_redirect(self) -> bool:
        return self.status in (301, 302, 307, 308)

    @property
    def is_live(self) -> bool:
        return self.status == 200


@dataclass
class OrphanLink:
    """Link ze zdrowej strony prowadzacy do martwego URL-a (link w pustke)."""

    dead_url: str
    sources: list[str]


@dataclass
class RedirectRule:
    """Proponowana regula przekierowania 301."""

    source: str  # sciezka lub pelny URL martwej karty
    target: str  # sciezka docelowa (istniejaca)
    reason: str  # dlaczego taki cel


@dataclass
class AuditReport:
    domain: str
    base_url: str
    total_urls: int = 0
    live_urls: int = 0
    live_url_list: list[str] = field(default_factory=list)
    dead_urls: list[UrlResult] = field(default_factory=list)
    dead_offers: list[UrlResult] = field(default_factory=list)
    redirects_ok: int = 0
    orphan_links: list[OrphanLink] = field(default_factory=list)
    sitemap_total: int = 0
    sitemap_dead: list[str] = field(default_factory=list)
    sitemap_dupes: list[str] = field(default_factory=list)
    sitemap_missing_offers: list[str] = field(default_factory=list)
    redirect_rules: list[RedirectRule] = field(default_factory=list)

    @property
    def dead_offers_count(self) -> int:
        return len(self.dead_offers)

    @property
    def orphan_links_count(self) -> int:
        return len(self.orphan_links)

    @property
    def missing_redirects_count(self) -> int:
        # martwe karty ofert, ktore nie sa obsluzone zadnym 301
        return sum(1 for u in self.dead_offers if not u.is_redirect)
