"""Компонентные тесты anti-bot-гарда на заглушках, которые сами перезагружают страницу."""

import pytest
from playwright.async_api import Page, Route

import allure
from pages.home_page import HomePage
from utils.antibot import SKIP_PREFIX, skip_if_antibot

pytestmark = [pytest.mark.component, pytest.mark.asyncio, allure.feature("Anti-bot гард")]

CHALLENGE = """<html><head><title>x</title><script src="https://servicepipe.tech/c.js"></script>
</head><body><div id="js-challenge-loader"></div>
<script>window.addEventListener('load', () => location.replace('/next?' + Math.random()));
</script></body></html>"""
REDIRECT_LOOP = """<html><head><title>Телепрограмма</title></head><body>
<script>window.addEventListener('load', () => location.replace('/loop?' + Math.random()));
</script></body></html>"""
REAL_PAGE = (
    "<html><head><title>Телепрограмма</title></head><body><a href='/x?region=1'>K</a></body></html>"
)


async def _serve(page: Page, pages: list[str]) -> None:
    """Отдать страницы по очереди (последняя повторяется); внешние скрипты — пустые."""
    calls = 0

    async def handle(route: Route) -> None:
        nonlocal calls
        if route.request.resource_type != "document":
            await route.fulfill(body="", content_type="text/javascript")
            return
        body = pages[min(calls, len(pages) - 1)]
        calls += 1
        await route.fulfill(body=body, content_type="text/html; charset=utf-8")

    await page.route("**/*", handle)


@allure.story("Перезагрузка страницы challenge'ем")
async def test_self_reloading_challenge_is_skipped_not_error(page: Page):
    """Challenge перезагружает страницу в момент проверки — это skip, а не ошибка playwright."""
    await _serve(page, [CHALLENGE])

    with pytest.raises(pytest.skip.Exception, match=SKIP_PREFIX):
        await HomePage(page).goto()


@allure.story("Перезагрузка страницы challenge'ем")
async def test_challenge_that_resolves_to_real_page_continues(page: Page):
    """После перезагрузки пришла настоящая страница — тест продолжается, а не пропускается."""
    await _serve(page, [CHALLENGE, REAL_PAGE])

    await HomePage(page).goto()

    assert "Телепрограмма" in await page.title()


@allure.story("Перезагрузка страницы challenge'ем")
async def test_redirect_loop_without_marker_fails_not_skips(page: Page):
    """Редирект-петля самого сайта без маркеров anti-bot — это дефект (fail), а не skip."""
    await _serve(page, [REDIRECT_LOOP])

    with pytest.raises(pytest.fail.Exception, match="заглушки anti-bot не видно"):
        await HomePage(page).goto()


@allure.story("Текст skip-причины")
async def test_skip_reason_has_no_query_string(page: Page):
    """В причину пропуска не попадает query-строка страницы капчи (IP клиента, токены)."""
    await _serve(page, ["<title>Captcha</title>"])

    with pytest.raises(pytest.skip.Exception) as info:
        await page.goto("https://russia-tv.online/x/?request_ip=1.2.3.4&token=abc")
        await skip_if_antibot(page)

    assert "request_ip" not in str(info.value)
    assert "russia-tv.online/x/" in str(info.value)
