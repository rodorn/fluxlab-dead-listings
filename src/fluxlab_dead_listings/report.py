"""Generator 1-stronicowego PDF-dowodu z audytu (HTML -> chrome --headless)."""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from .models import AuditReport

CHROME_CANDIDATES = [
    "google-chrome-stable",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


def _esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def build_html(report: AuditReport) -> str:
    r = report
    dead_rows = "".join(
        f"<tr><td>{_esc(u.url)}</td><td class='bad'>404</td>"
        f"<td>{'tak' if u.linked_from else 'nie'}</td></tr>"
        for u in r.dead_offers[:15]
    )
    if not dead_rows:
        dead_rows = (
            "<tr><td colspan='3' class='ok'>Nie wykryto martwych kart ofert.</td></tr>"
        )
    more = ""
    if len(r.dead_offers) > 15:
        more = f"<p class='muted'>... oraz {len(r.dead_offers) - 15} kolejnych martwych kart (pełna lista w załączonym CSV).</p>"

    today = date.today().strftime("%d.%m.%Y")
    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<style>
  @page {{ size: A4; margin: 16mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: 'DejaVu Sans', Arial, sans-serif; color: #1a1a1a; font-size: 12px; }}
  h1 {{ font-size: 20px; margin: 0 0 2px; }}
  .brand {{ color: #0b6b53; font-weight: 700; letter-spacing: 0.5px; }}
  .sub {{ color: #555; margin: 0 0 14px; }}
  .kpis {{ display: flex; gap: 10px; margin: 14px 0; }}
  .kpi {{ flex: 1; border: 1px solid #ddd; border-radius: 8px; padding: 10px; text-align: center; }}
  .kpi .n {{ font-size: 26px; font-weight: 800; }}
  .kpi.red .n {{ color: #c0392b; }}
  .kpi .l {{ font-size: 10px; color: #666; text-transform: uppercase; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 6px; font-size: 10.5px; }}
  th, td {{ border: 1px solid #e2e2e2; padding: 5px 7px; text-align: left; word-break: break-all; }}
  th {{ background: #f4f4f4; }}
  .bad {{ color: #c0392b; font-weight: 700; }}
  .ok {{ color: #0b6b53; }}
  .muted {{ color: #888; font-size: 10px; }}
  .box {{ background: #f8f9fa; border-left: 3px solid #0b6b53; padding: 8px 12px; margin: 12px 0; }}
  footer {{ margin-top: 18px; font-size: 10px; color: #777; border-top: 1px solid #eee; padding-top: 8px; }}
</style></head><body>
  <div class="brand">FluxLab</div>
  <h1>Audyt martwych ofert: {_esc(r.domain)}</h1>
  <p class="sub">Wykrywanie kart 404, linków w pustkę i braków w sitemap. Data: {today}</p>

  <div class="kpis">
    <div class="kpi red"><div class="n">{r.dead_offers_count}</div><div class="l">martwych kart (404)</div></div>
    <div class="kpi red"><div class="n">{r.orphan_links_count}</div><div class="l">linków w pustkę</div></div>
    <div class="kpi"><div class="n">{r.redirects_ok}</div><div class="l">poprawnych 301</div></div>
    <div class="kpi red"><div class="n">{len(r.sitemap_dead)}</div><div class="l">martwych w sitemap</div></div>
  </div>

  <div class="box">
    Na stronie <b>{_esc(r.domain)}</b> wykryto <b>{r.dead_offers_count}</b> kart ofert zwracających twardy błąd 404
    zamiast przekierowania 301. Do <b>{r.orphan_links_count}</b> z nich nadal prowadzą linki z działających podstron,
    a klient trafia na pustą stronę. To spalony budżet crawlowania Google i utracone pozycje w wynikach wyszukiwania.
  </div>

  <h3>Przykładowe martwe karty ofert</h3>
  <table>
    <tr><th>URL karty</th><th>Status</th><th>Linki prowadzą tu z serwisu</th></tr>
    {dead_rows}
  </table>
  {more}

  <div class="box">
    <b>Co dostajesz w naprawie:</b> gotowa mapa {len(r.redirect_rules)} przekierowań 301 (CSV + reguły nginx i .htaccess)
    oraz poprawiona sitemap bez martwych adresów. Wdrożenie odzyskuje ruch, który dziś ginie na błędach 404.
  </div>

  <footer>
    FluxLab, automatyzacja i SEO dla firm. Kontakt: fluxlab.pl. Raport wygenerowany automatycznie na podstawie
    publicznie dostępnych podstron serwisu {_esc(r.domain)}.
  </footer>
</body></html>
"""


def _find_chrome() -> str | None:
    for name in CHROME_CANDIDATES:
        path = shutil.which(name)
        if path:
            return path
    return None


def render_pdf(report: AuditReport, out_pdf: str | Path) -> Path:
    """Renderuje PDF przez chrome headless. Zwraca sciezke do PDF.

    Jesli chrome nie jest dostepny, zapisuje obok plik .html jako fallback.
    """
    out_pdf = Path(out_pdf)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_html(report)

    chrome = _find_chrome()
    if not chrome:
        fallback = out_pdf.with_suffix(".html")
        fallback.write_text(html_text, encoding="utf-8")
        raise RuntimeError(
            f"Nie znaleziono chrome (google-chrome-stable). Zapisano HTML: {fallback}"
        )

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "raport.html"
        src.write_text(html_text, encoding="utf-8")
        cmd = [
            chrome,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            f"--print-to-pdf={out_pdf}",
            "--no-pdf-header-footer",
            "--print-to-pdf-no-header",
            src.as_uri(),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=90)
    return out_pdf
