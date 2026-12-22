"""Распознавание ответов anti-bot защиты сайта вместо настоящего контента.

Сайт стоит за защитой servicepipe: IP облачных раннеров (GitHub Actions) и части
провайдеров получают JS-challenge, интерактивную капчу или страницу «403 – Доступ запрещён»
со статусом 200. Проверять статус-код, DOM и время такого ответа бессмысленно — тест обязан
это распознать и пропуститься с понятной причиной, а не упасть и не «пройти» на странице
блокировки. Защита не обходится: нужен доступ без капчи (whitelist IP или стенд).
"""

import asyncio
import re
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import pytest
from playwright.async_api import Error as PlaywrightError

if TYPE_CHECKING:
    from playwright.async_api import Page, Response

SKIP_PREFIX = "blocked by anti-bot"

_RECHECK_ATTEMPTS = 3
_RECHECK_PAUSE = 0.5
_LOOP_REASON = "JS-challenge: страница непрерывно перезагружается"

_HEAD_LIMIT = 8192

_MARKERS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"servicepipe\.tech|js-challenge-loader"), "JS-challenge servicepipe"),
    (
        re.compile(r"<title>\s*Captcha\s*</title>|captcha_image\.php", re.IGNORECASE),
        "интерактивная капча",
    ),
    (re.compile(r"Требуется дополнительная проверка"), "интерактивная капча"),
    (re.compile(r"403 – Доступ запрещён"), "страница блокировки 403"),
)


def detect_antibot(body: str) -> str | None:
    """Определить, что тело ответа — заглушка anti-bot, а не страница сайта.

    Args:
        body: Текст HTTP-ответа или HTML страницы.

    Returns:
        Описание заглушки или None, если это обычный контент.
    """
    head = body[:_HEAD_LIMIT]
    for pattern, reason in _MARKERS:
        if pattern.search(head):
            return reason
    return None


def skip_reason(reason: str, target: str) -> str:
    """Сформировать единый текст skip-причины (по нему работает Allure-категория и сводка)."""
    return f"{SKIP_PREFIX}: {reason} вместо {target}"


async def skip_if_antibot(page: "Page") -> None:
    """Пропустить тест, если текущая страница — заглушка anti-bot.

    Вызывается после навигации (``BasePage.goto`` делает это сам). JS-challenge может
    сам перезагрузить страницу: тогда ``page.content()`` падает с «page is navigating».
    Такую перезагрузку дожидаемся и перепроверяем (до 3 попыток): настоящий сайт после
    неё — продолжаем, снова заглушка — skip. Если все попытки страница перезагружается, решает
    то, видели ли мы маркер заглушки: видели — зациклился challenge (skip), не видели — это
    редирект-петля самого сайта, то есть дефект (fail), а не anti-bot.
    """
    reason = _LOOP_REASON
    seen_marker = False
    # На зациклившейся странице content() не успевает прочитаться ни разу, поэтому маркер
    # ищем и в телах документов, которые приходят при перезагрузках во время проверки.
    nav_markers: list[str] = []

    async def on_response(response: "Response") -> None:
        if not response.request.is_navigation_request() or response.frame != page.main_frame:
            return
        try:
            found = detect_antibot(await response.text())
        except PlaywrightError:
            return
        if found:
            nav_markers.append(found)

    page.on("response", on_response)
    try:
        for attempt in range(_RECHECK_ATTEMPTS):
            if attempt:
                await asyncio.sleep(_RECHECK_PAUSE)
            try:
                found = detect_antibot(await page.content())
            except PlaywrightError as exc:
                if "navigating" not in str(exc):
                    raise
                await page.wait_for_load_state()
                continue
            if found is None:
                return
            reason = found
            seen_marker = True
            await page.wait_for_load_state()
    finally:
        page.remove_listener("response", on_response)
    if not seen_marker and not nav_markers:
        pytest.fail(
            f"страница непрерывно перезагружается, заглушки anti-bot не видно: {_strip(page.url)}"
        )
    pytest.skip(skip_reason(reason, _strip(page.url)))


def _strip(url: str) -> str:
    """URL без query и fragment: у страницы капчи в них IP клиента и длинные токены."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path}"
