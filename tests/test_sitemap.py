"""Testy parsowania sitemap, duplikatow i budowy czystej sitemap."""

from fluxlab_dead_listings.sitemap import (
    build_clean_sitemap,
    find_duplicates,
    parse_sitemap,
)

URLSET = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://x.pl/</loc></url>
  <url><loc>https://x.pl/oferty/</loc></url>
  <url><loc>https://x.pl/oferty/</loc></url>
</urlset>"""

INDEX = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://x.pl/sitemap-1.xml</loc></sitemap>
  <sitemap><loc>https://x.pl/sitemap-2.xml</loc></sitemap>
</sitemapindex>"""


def test_parse_urlset():
    locs = parse_sitemap(URLSET)
    assert locs == [
        "https://x.pl/",
        "https://x.pl/oferty/",
        "https://x.pl/oferty/",
    ]


def test_parse_sitemapindex():
    locs = parse_sitemap(INDEX)
    assert locs == ["https://x.pl/sitemap-1.xml", "https://x.pl/sitemap-2.xml"]


def test_parse_empty():
    assert parse_sitemap("") == []
    assert parse_sitemap("   ") == []


def test_parse_malformed_falls_back():
    broken = (
        "<urlset><url><loc>https://x.pl/a</loc></url><url><loc>https://x.pl/b</loc>"
    )
    locs = parse_sitemap(broken)
    assert "https://x.pl/a" in locs
    assert "https://x.pl/b" in locs


def test_find_duplicates():
    dupes = find_duplicates(parse_sitemap(URLSET))
    assert dupes == ["https://x.pl/oferty/"]


def test_build_clean_sitemap_dedupes_and_sorts():
    xml = build_clean_sitemap(["https://x.pl/b", "https://x.pl/a", "https://x.pl/b"])
    assert xml.count("<loc>") == 2
    assert xml.index("https://x.pl/a") < xml.index("https://x.pl/b")
    assert xml.startswith("<?xml")
