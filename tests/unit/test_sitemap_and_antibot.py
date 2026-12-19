"""Unit-тесты разборщиков robots.txt / sitemap и детектора anti-bot заглушек."""

import pytest
from pydantic import ValidationError

from utils.antibot import detect_antibot
from utils.sitemap import parse_robots_txt, parse_sitemap_index

pytestmark = pytest.mark.unit

SITEMAP_INDEX = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://example.org/sitemap-static.xml</loc></sitemap>
  <sitemap><loc> https://example.org/sitemap-epg.xml </loc><lastmod>2026-12-01</lastmod></sitemap>
</sitemapindex>"""


class TestParseSitemapIndex:
    def test_valid_index_is_parsed(self):
        index = parse_sitemap_index(SITEMAP_INDEX)
        locs = [str(s.loc) for s in index.sitemaps]
        assert locs == [
            "https://example.org/sitemap-static.xml",
            "https://example.org/sitemap-epg.xml",
        ], f"Неверно разобраны ссылки: {locs}"
        assert index.sitemaps[1].lastmod == "2026-12-01"

    def test_urlset_instead_of_index_is_rejected(self):
        urlset = SITEMAP_INDEX.replace("sitemapindex", "urlset")
        with pytest.raises(ValueError, match="sitemapindex"):
            parse_sitemap_index(urlset)

    def test_empty_index_is_rejected(self):
        empty = '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>'
        with pytest.raises(ValidationError):
            parse_sitemap_index(empty)

    def test_relative_loc_is_rejected(self):
        relative = SITEMAP_INDEX.replace("https://example.org/sitemap-static.xml", "/s.xml")
        with pytest.raises(ValidationError):
            parse_sitemap_index(relative)

    @pytest.mark.parametrize(
        "body",
        [
            pytest.param("<!DOCTYPE html><html><body></body></html>", id="well-formed-html"),
            pytest.param('<html><meta charset="UTF-8"><body>', id="broken-html-challenge"),
        ],
    )
    def test_html_body_is_rejected(self, body):
        """Заглушка anti-bot (HTML) не должна молча превратиться в пустой индекс."""
        with pytest.raises(ValueError):
            parse_sitemap_index(body)


class TestParseRobotsTxt:
    def test_wildcard_group_and_sitemap(self):
        robots = parse_robots_txt(
            "User-agent: Yandex\nDisallow: /only-yandex\n\n"
            "User-agent: *\nDisallow: /api/*  # служебное\nDisallow:\nAllow: /faq/$\n"
            "Sitemap: https://example.org/sitemap.xml\n"
        )
        assert robots.disallow == ["/api/*"], "Правила чужой группы или пустой Disallow попали в *"
        assert robots.allow == ["/faq/$"]
        assert [str(s) for s in robots.sitemaps] == ["https://example.org/sitemap.xml"]

    def test_invalid_sitemap_url_is_rejected(self):
        with pytest.raises(ValidationError):
            parse_robots_txt("Sitemap: not-a-url\n")


class TestDetectAntibot:
    @pytest.mark.parametrize(
        ("body", "expected"),
        [
            pytest.param(
                '<script src="https://servicepipe.tech/loaders/x.js"></script>',
                "JS-challenge servicepipe",
                id="servicepipe-challenge",
            ),
            pytest.param(
                "<title>403 – Доступ запрещён | ExampleTV</title>",
                "страница блокировки 403",
                id="block-page-403",
            ),
            pytest.param("<title>Телепрограмма</title>", None, id="real-page"),
            pytest.param("User-agent: *\nDisallow: /api/*", None, id="robots-txt"),
        ],
    )
    def test_detect(self, body, expected):
        assert detect_antibot(body) == expected
