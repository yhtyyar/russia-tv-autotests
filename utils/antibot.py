"""Распознавание ответов anti-bot защиты сайта вместо настоящего контента.

Сайт стоит за защитой servicepipe: IP облачных раннеров (GitHub Actions) и части
провайдеров получают JS-challenge, интерактивную капчу или страницу «403 – Доступ запрещён»
со статусом 200. Проверять статус-код, DOM и время такого ответа бессмысленно — тест обязан
это распознать и пропуститься с понятной причиной, а не упасть и не «пройти» на странице
блокировки. Защита не обходится: нужен доступ без капчи (whitelist IP или стенд).
"""

import re
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from playwright.async_api import Page

SKIP_PREFIX = "blocked by anti-bot"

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

    Вызывается после навигации (``BasePage.goto`` делает это сам).
    """
    reason = detect_antibot(await page.content())
    if reason:
        pytest.skip(skip_reason(reason, page.url))
