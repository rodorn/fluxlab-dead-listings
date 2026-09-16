"""Warstwa pobierania: tryb LIVE (requests) i tryb PRZYKLAD (lokalne fixture)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

from .models import Fetched

USER_AGENT = "FluxLab-DeadListings/0.1 (+https://fluxlab.pl; audyt martwych ofert)"


class LiveFetcher:
    """Realne zapytania HTTP. Nie podaza za przekierowaniem, respektuje throttling."""

    def __init__(self, delay: float = 1.0, timeout: float = 15.0):
        import requests  # import lokalny, zeby tryb PRZYKLAD dzialal bez requests

        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.delay = delay
        self.timeout = timeout
        self._last = 0.0

    def _throttle(self) -> None:
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()

    def fetch(self, url: str) -> Fetched:
        import requests

        self._throttle()
        try:
            resp = self.session.get(url, allow_redirects=False, timeout=self.timeout)
        except requests.RequestException as exc:
            return Fetched(url=url, status=0, error=str(exc))

        ctype = resp.headers.get("Content-Type", "")
        location = resp.headers.get("Location")
        if location:
            location = urljoin(url, location)
        html = None
        if resp.status_code == 200 and "html" in ctype.lower():
            html = resp.text
        return Fetched(
            url=url,
            status=resp.status_code,
            location=location,
            html=html,
            content_type=ctype,
        )


class SampleFetcher:
    """Odtwarza odpowiedzi z lokalnego manifestu JSON (tryb PRZYKLAD, offline)."""

    def __init__(self, manifest_path: str | Path):
        self.root = Path(manifest_path).parent
        data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
        self.base_url = data["base_url"].rstrip("/") + "/"
        self.sitemap_url = data.get("sitemap_url")
        self.sitemap_xml = data.get("sitemap_xml", "")
        self._pages: dict[str, dict] = {}
        for entry in data["pages"]:
            self._pages[self._norm(entry["url"])] = entry

    def _norm(self, url: str) -> str:
        # normalizacja wzgledna/absolutna do pelnego URL-a
        return urljoin(self.base_url, url)

    def fetch(self, url: str) -> Fetched:
        key = self._norm(url)
        if key == self._norm(self.sitemap_url or ""):
            return Fetched(
                url=key,
                status=200,
                html=self.sitemap_xml,
                content_type="application/xml",
            )
        entry = self._pages.get(key)
        if entry is None:
            return Fetched(url=key, status=404)
        status = entry.get("status", 200)
        location = entry.get("location")
        if location:
            location = self._norm(location)
        html = None
        if status == 200:
            if "html_file" in entry:
                html = (self.root / entry["html_file"]).read_text(encoding="utf-8")
            else:
                html = entry.get("html", "")
        return Fetched(
            url=key,
            status=status,
            location=location,
            html=html,
            content_type="text/html" if status == 200 else "",
        )


def same_host(base_url: str, url: str) -> bool:
    b = urlparse(base_url).netloc.lower().replace("www.", "")
    u = urlparse(url).netloc.lower().replace("www.", "")
    return u == "" or u == b
