"""Общие фикстуры интеграционных тестов: HTTP-клиент сайта с распознаванием anti-bot."""

from collections.abc import AsyncGenerator, Awaitable, Callable

import httpx
import pytest
import pytest_asyncio

import allure
from config.settings import get_settings
from utils.antibot import detect_antibot

Fetch = Callable[[str], Awaitable[httpx.Response]]


@pytest_asyncio.fixture
async def fetch() -> AsyncGenerator[Fetch, None]:
    """GET относительного пути сайта; заглушка anti-bot — skip с причиной, а не «зелёный» тест.

    Тело ответа прикладывается к Allure, чтобы по отчёту было видно, что именно вернул сайт.
    """
    base_url = get_settings().base_url.rstrip("/")
    async with httpx.AsyncClient(base_url=base_url, timeout=15.0) as client:

        async def _fetch(path: str) -> httpx.Response:
            with allure.step(f"GET {path}"):
                response = await client.get(path)
                allure.attach(
                    response.text[:2000],
                    name=f"{response.status_code} {path}",
                    attachment_type=allure.attachment_type.TEXT,
                )
            blocked = detect_antibot(response.text)
            if blocked:
                pytest.skip(
                    f"Сайт вернул {blocked} вместо {path} — проверять нечего (IP заблокирован)"
                )
            return response

        yield _fetch
