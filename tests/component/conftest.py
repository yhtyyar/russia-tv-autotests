"""Компонентные тесты Page Object на сохранённой разметке, без живого сайта.

Все запросы браузера перехватываются: страницы сайта отдаются из ``fixtures/``,
остальное (внешние скрипты, метрики) обрывается. Поэтому тесты детерминированы
и идут в CI, где сам сайт блокирует раннеры.
"""

from collections.abc import AsyncGenerator
from pathlib import Path
from urllib.parse import urlparse

import pytest_asyncio
from playwright.async_api import Page, Route

from config.settings import get_settings

FIXTURES = Path(__file__).parent / "fixtures"
PAGES = {"/": "home.html", "/1kanal": "channel.html"}


@pytest_asyncio.fixture
async def site(page: Page) -> AsyncGenerator[Page, None]:
    """Страница, у которой домен сайта обслуживается из HTML-фикстур."""
    site_host = urlparse(get_settings().base_url).hostname

    async def handle(route: Route) -> None:
        url = urlparse(route.request.url)
        fixture = PAGES.get(url.path)
        if url.hostname == site_host and fixture:
            await route.fulfill(
                body=(FIXTURES / fixture).read_text(encoding="utf-8"),
                content_type="text/html; charset=utf-8",
            )
        else:
            await route.abort()

    await page.route("**/*", handle)
    yield page
