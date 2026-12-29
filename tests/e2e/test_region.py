"""E2E-тесты выбора региона: от него зависят ссылки на каналы (``?region=N``)."""

import re

import pytest
from playwright.async_api import Page, expect

from pages.home_page import HomePage

# Регион по умолчанию сайт определяет сам, поэтому берём тот из двух, который сейчас не выбран.
REGIONS = {"16": "Татарстан, Респ.", "1": "Адыгея, Респ."}


async def _select_other_region(home: HomePage) -> tuple[re.Pattern[str], str]:
    """Выбрать регион, отличный от текущего; вернуть шаблон ссылки на канал и название региона."""
    current = await home.visible_channel_cards().first.get_attribute("href") or ""
    region_id, name = next(
        (id_, name) for id_, name in REGIONS.items() if not current.endswith(f"region={id_}")
    )
    await home.select_region(name)
    return re.compile(rf"[?&]region={region_id}$"), name


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_selected_region_applies_to_all_channel_links(page: Page):
    """Выбор региона меняет ссылки всех каналов, в том числе после обновления страницы ``?region=N``."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    link, name = await _select_other_region(home)
    await page.reload(wait_until="domcontentloaded")

    await expect(home.region_input).to_have_attribute("placeholder", name)
    await expect(home.visible_channel_cards().first).to_have_attribute("href", link)
    hrefs = await home.visible_channel_cards().evaluate_all(
        "cards => cards.map(card => card.getAttribute('href'))"
    )
    wrong = [href for href in hrefs if not link.search(href)]
    assert not wrong, f"Ссылки не перешли на регион «{name}»: {wrong}"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_selected_region_is_remembered_on_next_visit(
    page: Page, request: pytest.FixtureRequest
):
    """Главная, открытая заново по адресу без параметра, должна помнить выбранный регион."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    link, name = await _select_other_region(home)
    await expect(home.visible_channel_cards().first).to_have_attribute("href", link)
    await expect(home.region_input).to_have_attribute("placeholder", name)

    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    await expect(home.region_input).to_have_attribute("placeholder", re.compile(r"\S"))

    # Маркер здесь, а не на функции: сбой до этой строки — не известный дефект, а настоящее падение
    request.applymarker(
        pytest.mark.xfail(
            raises=AssertionError,
            strict=True,
            reason="Главная без ?region= не учитывает сохранённый регион (cookie userRegionCode), "
            "хотя страница канала учитывает; наблюдение 2026-12-28",
        )
    )
    await expect(home.visible_channel_cards().first).to_have_attribute("href", link)
