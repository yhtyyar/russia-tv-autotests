"""Тесты доступности через Axe-core и Playwright.

Проверяет соответствие WCAG 2.1 AA для критических страниц.
"""

import re
from pathlib import Path

import pytest
from playwright.async_api import Page, expect

from pages.channel_page import ChannelPage
from pages.home_page import HomePage
from pages.schedule_page import SchedulePage

AXE_PATH = Path(__file__).parents[2] / "node_modules" / "axe-core" / "axe.min.js"

# Известные нарушения сайта (наблюдение 2026-12-28): правило axe и примета элемента в его HTML.
# Привязка к элементу, а не ко всему правилу: то же нарушение в другом месте роняет тест.
KNOWN_VIOLATIONS = [
    # Полоса жанровых категорий прокручивается только мышью или пальцем
    (
        "scrollable-region-focusable",
        'class="w-full h-full no-scrollbar overflow-scroll inline-flex duration-300 ease-in '
        'px-3 md:px-6 lg:px-8 xl:px-6"',
    ),
    # Список передач на странице канала — то же самое
    (
        "scrollable-region-focusable",
        'contain:strict;width:100%;height:100%;" class="overflow-auto no-scrollbar"',
    ),
    # Cookie-баннер: оранжевый #ff8400 с белым даёт контраст 2,45 при норме 4,5.
    # Ссылка на ту же страницу есть и в футере, поэтому примета — класс, а не адрес
    ("color-contrast", 'class="text-content-brand-default underline"> cookie-файлов'),
    ("color-contrast", 'data-test="cookie-agree-button"'),
]


def _is_known(rule: str, html: str) -> bool:
    return any(rule == known and marker in html for known, marker in KNOWN_VIOLATIONS)


async def _new_violations(page: Page) -> list[str]:
    """Прогнать axe и вернуть критичные и серьёзные нарушения, которых нет среди известных."""
    # Без файла axe тест обязан упасть: иначе «проверка доступности» ничего не проверяет
    assert AXE_PATH.exists(), f"Нет {AXE_PATH}: выполните npm install"
    await page.add_script_tag(path=AXE_PATH)
    violations = await page.evaluate(
        """() => axe.run(
            // Рекламный скрипт на мгновение вставляет картинку-приманку без alt — это не разметка сайта
            {exclude: [["img[src*='/ads/system/']"]]},
            {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa']}},
        ).then(results => results.violations)"""
    )
    return [
        f"{v['impact']}: {v['id']} — {v['help']}: {node['html'][:200]}"
        for v in violations
        if v["impact"] in ("critical", "serious")
        for node in v["nodes"]
        if not _is_known(v["id"], node["html"])
    ]


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_home_page_accessibility(page: Page):
    """На главной нет новых критичных и серьёзных нарушений доступности."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    # Передачи появляются позже карточек; без них axe не проверит контраст половины текста
    await expect(home.card_program("Первый канал")).to_have_text(re.compile(r"\S"))

    violations = await _new_violations(page)
    assert not violations, "\n".join(violations)


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_schedule_page_accessibility(page: Page):
    """На странице расписания нет новых критичных и серьёзных нарушений доступности."""
    schedule = SchedulePage(page)
    await schedule.goto()
    await expect(page.locator("[data-test='epg-program-title']").first).to_have_text(
        re.compile(r"\S")
    )

    violations = await _new_violations(page)
    assert not violations, "\n".join(violations)


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_channel_page_accessibility(page: Page):
    """На странице канала нет новых критичных и серьёзных нарушений доступности."""
    channel = ChannelPage(page, slug="1kanal")
    await channel.goto()
    await channel.expect_programs_loaded()

    violations = await _new_violations(page)
    assert not violations, "\n".join(violations)


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_first_tab_moves_focus_into_page(page: Page):
    """Первое нажатие Tab переносит фокус на элемент страницы."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await page.keyboard.press("Tab")
    focused = await page.evaluate("() => document.activeElement.tagName")
    assert focused != "BODY", "Ни один элемент не получил фокус с клавиатуры"
