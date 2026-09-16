"""CLI FluxLab Dead Listings: tryb PRZYKLAD (offline) i tryb LIVE (domena komisu)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

from .crawler import crawl
from .fetcher import LiveFetcher, SampleFetcher
from .redirects import to_csv, to_htaccess, to_nginx
from .report import render_pdf
from .sitemap import build_clean_sitemap

SAMPLE_MANIFEST = Path(__file__).resolve().parents[2] / "tests" / "sample" / "site.json"


def _write_deliverables(report, out_dir: Path, prefix: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    csv_path = out_dir / f"{prefix}_301.csv"
    csv_path.write_text(to_csv(report.redirect_rules), encoding="utf-8")
    written.append(csv_path)

    nginx_path = out_dir / f"{prefix}_301.nginx.conf"
    nginx_path.write_text(to_nginx(report.redirect_rules), encoding="utf-8")
    written.append(nginx_path)

    htaccess_path = out_dir / f"{prefix}_301.htaccess"
    htaccess_path.write_text(to_htaccess(report.redirect_rules), encoding="utf-8")
    written.append(htaccess_path)

    sitemap_path = out_dir / f"{prefix}_sitemap.xml"
    sitemap_path.write_text(build_clean_sitemap(report.live_url_list), encoding="utf-8")
    written.append(sitemap_path)
    return written


def _print_summary(report) -> None:
    r = report
    print(f"\n=== Audyt: {r.domain} ===")
    print(f"Przeskanowane URL-e:        {r.total_urls}")
    print(f"Zyjace (200):               {r.live_urls}")
    print(f"Poprawne przekierowania 301:{r.redirects_ok}")
    print(f"Martwe karty ofert (404):   {r.dead_offers_count}")
    print(f"Wszystkie martwe URL (404): {len(r.dead_urls)}")
    print(f"Linki w pustke:             {r.orphan_links_count}")
    print(
        f"Sitemap: wpisow {r.sitemap_total}, martwych {len(r.sitemap_dead)}, "
        f"duplikatow {len(r.sitemap_dupes)}, brakujacych ofert {len(r.sitemap_missing_offers)}"
    )
    print(f"Wygenerowanych regul 301:   {len(r.redirect_rules)}")


def run(fetcher, base_url, sitemap_url, out_dir, prefix, max_pages, verbose):
    report = crawl(
        fetcher, base_url, sitemap_url=sitemap_url, max_pages=max_pages, verbose=verbose
    )

    _print_summary(report)
    out_dir = Path(out_dir)
    written = _write_deliverables(report, out_dir, prefix)

    pdf_path = out_dir / f"{prefix}_raport.pdf"
    try:
        render_pdf(report, pdf_path)
        written.insert(0, pdf_path)
    except RuntimeError as exc:
        print(f"[UWAGA] PDF: {exc}", file=sys.stderr)

    print("\nWygenerowane pliki:")
    for p in written:
        print(f"  {p}")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="fluxlab-dead-listings",
        description="Audyt martwych ofert (404 -> 301) dla komisow i dealerow aut.",
    )
    sub = parser.add_subparsers(dest="mode", required=True)

    p_live = sub.add_parser("live", help="Audyt realnej domeny komisu.")
    p_live.add_argument("domain", help="np. https://komis-przyklad.pl")
    p_live.add_argument(
        "--sitemap", default=None, help="URL sitemap (domyslnie <domena>/sitemap.xml)"
    )
    p_live.add_argument("--out", default="out", help="katalog wynikowy")
    p_live.add_argument("--prefix", default=None, help="prefiks nazw plikow")
    p_live.add_argument("--max-pages", type=int, default=300)
    p_live.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="opoznienie miedzy zapytaniami (s), throttling",
    )
    p_live.add_argument("-v", "--verbose", action="store_true")

    p_sample = sub.add_parser("sample", help="Tryb PRZYKLAD na lokalnym zestawie.")
    p_sample.add_argument("--manifest", default=str(SAMPLE_MANIFEST))
    p_sample.add_argument("--out", default="out")
    p_sample.add_argument("--prefix", default="sample")
    p_sample.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args(argv)

    if args.mode == "sample":
        fetcher = SampleFetcher(args.manifest)
        run(
            fetcher,
            fetcher.base_url,
            fetcher.sitemap_url,
            args.out,
            args.prefix,
            300,
            args.verbose,
        )
        return 0

    # tryb live
    base_url = args.domain if "://" in args.domain else "https://" + args.domain
    sitemap_url = args.sitemap or urljoin(base_url.rstrip("/") + "/", "sitemap.xml")
    prefix = args.prefix or urlparse(base_url).netloc.replace(".", "_")
    fetcher = LiveFetcher(delay=args.delay)
    run(fetcher, base_url, sitemap_url, args.out, prefix, args.max_pages, args.verbose)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
