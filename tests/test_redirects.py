"""Testy generowania mapy 301 (propozycja celu + eksport CSV/nginx/htaccess)."""

from fluxlab_dead_listings.models import UrlResult
from fluxlab_dead_listings.redirects import (
    build_redirect_rules,
    propose_target,
    to_csv,
    to_htaccess,
    to_nginx,
)


def test_propose_target_prefers_living_ancestor():
    live = {"/oferty/", "/"}
    target, reason = propose_target("https://x.pl/oferty/audi-a4-2018-111", live)
    assert target == "/oferty/"
    assert "nadrzedny" in reason


def test_propose_target_falls_back_to_listing():
    live = {"/", "/samochody"}
    target, _ = propose_target("https://x.pl/oferta/bmw-320d-222", live)
    assert target == "/samochody"


def test_propose_target_falls_back_to_home():
    live = {"/"}
    target, reason = propose_target("https://x.pl/oferta/bmw-320d-222", live)
    assert target == "/"
    assert "glowna" in reason


def test_build_redirect_rules_for_dead_offers():
    dead = [
        UrlResult(url="https://x.pl/oferta/bmw-320d-222", status=404, is_offer=True),
        UrlResult(url="https://x.pl/oferta/vw-golf-333", status=404, is_offer=True),
    ]
    live = ["https://x.pl/", "https://x.pl/oferty/"]
    rules = build_redirect_rules(dead, live)
    assert len(rules) == 2
    assert all(r.target == "/oferty/" for r in rules)
    assert {r.source for r in rules} == {
        "/oferta/bmw-320d-222",
        "/oferta/vw-golf-333",
    }


def test_no_rule_when_source_equals_target():
    dead = [UrlResult(url="https://x.pl/oferty/", status=404, is_offer=True)]
    rules = build_redirect_rules(dead, ["https://x.pl/oferty/"])
    assert rules == []


def test_csv_export_header_and_rows():
    dead = [UrlResult(url="https://x.pl/oferta/bmw-1", status=404, is_offer=True)]
    rules = build_redirect_rules(dead, ["https://x.pl/", "https://x.pl/oferty/"])
    csv_text = to_csv(rules)
    assert "source_path,target_path,http_code,uzasadnienie" in csv_text
    assert "/oferta/bmw-1,/oferty/,301," in csv_text


def test_nginx_and_htaccess_syntax():
    dead = [UrlResult(url="https://x.pl/oferta/bmw-1", status=404, is_offer=True)]
    rules = build_redirect_rules(dead, ["https://x.pl/", "https://x.pl/oferty/"])
    nginx = to_nginx(rules)
    assert "location = /oferta/bmw-1 { return 301 /oferty/; }" in nginx
    htaccess = to_htaccess(rules)
    assert "Redirect 301 /oferta/bmw-1 /oferty/" in htaccess


def test_no_em_dash_in_output():
    dead = [UrlResult(url="https://x.pl/oferta/bmw-1", status=404, is_offer=True)]
    rules = build_redirect_rules(dead, ["https://x.pl/", "https://x.pl/oferty/"])
    for text in (to_csv(rules), to_nginx(rules), to_htaccess(rules)):
        assert "—" not in text
