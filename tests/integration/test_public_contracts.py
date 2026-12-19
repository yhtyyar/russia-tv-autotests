"""Контрактные тесты публичных служебных ответов сайта: robots.txt и sitemap index.

Ответ проверяется по схеме (pydantic-модели в ``utils/sitemap.py``), а не только по статусу:
ломается формат — падает тест, даже если сервер отвечает 200.
"""

from urllib.parse import urlparse

import pytest

from config.settings import get_settings
from tests.integration.conftest import Fetch
from utils.sitemap import parse_robots_txt, parse_sitemap_index

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]

SITE_HOST = urlparse(get_settings().base_url).hostname


async def test_robots_txt_contract(fetch: Fetch):
    """robots.txt: text/plain, ссылка на sitemap своего домена, служебное закрыто от индексации."""
    response = await fetch("/robots.txt")
    assert response.status_code == 200, f"статус {response.status_code}"
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/plain"), f"content-type {content_type!r}"

    robots = parse_robots_txt(response.text)
    sitemap_urls = [str(url) for url in robots.sitemaps]
    assert f"https://{SITE_HOST}/sitemap.xml" in sitemap_urls, f"Sitemap-директивы: {sitemap_urls}"
    for private_path in ("/api/*", "/profile"):
        assert private_path in robots.disallow, (
            f"{private_path} не закрыт от индексации, Disallow: {robots.disallow}"
        )


async def test_sitemap_index_contract(fetch: Fetch):
    """sitemap.xml: валидный sitemap index, только https-ссылки своего домена, без дублей."""
    response = await fetch("/sitemap.xml")
    assert response.status_code == 200, f"статус {response.status_code}"
    content_type = response.headers.get("content-type", "")
    assert "xml" in content_type, f"content-type {content_type!r}"

    index = parse_sitemap_index(response.text)
    locs = [str(entry.loc) for entry in index.sitemaps]
    foreign = [loc for loc in locs if urlparse(loc).hostname != SITE_HOST]
    assert not foreign, f"Ссылки на чужие домены: {foreign}"
    insecure = [loc for loc in locs if urlparse(loc).scheme != "https"]
    assert not insecure, f"Ссылки не по https: {insecure}"
    duplicates = sorted({loc for loc in locs if locs.count(loc) > 1})
    assert not duplicates, f"Дубли в индексе: {duplicates}"
    names = {urlparse(loc).path for loc in locs}
    for required in ("/sitemap-static.xml", "/sitemap-epg.xml"):
        assert required in names, f"В индексе нет {required}; есть {len(names)} файлов"
