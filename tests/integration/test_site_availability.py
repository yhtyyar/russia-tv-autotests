"""Интеграционные тесты доступности страниц сайта (HTTP, без браузера).

Если сайт отдаёт заглушку anti-bot, фикстура ``fetch`` пропускает тест с причиной.
"""

import pytest

from tests.integration.conftest import Fetch

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


@pytest.mark.parametrize("path", ["/", "/epg"], ids=["home", "epg"])
async def test_page_returns_html(fetch: Fetch, path: str):
    """Главная и расписание отвечают 200 и отдают HTML."""
    response = await fetch(path)
    assert response.status_code == 200, f"{path}: статус {response.status_code}"
    content_type = response.headers.get("content-type", "")
    assert "text/html" in content_type, f"{path}: content-type {content_type!r}"


async def test_home_page_contains_channel_content(fetch: Fetch):
    """SSR-HTML главной содержит контент о каналах, а не пустой каркас SPA."""
    response = await fetch("/")
    text = response.text.lower()
    assert "канал" in text or "телепрограмма" in text, "В HTML главной нет упоминания каналов"
