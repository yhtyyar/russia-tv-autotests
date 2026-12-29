"""E2E-тесты главной страницы russia-tv.online."""

import re

import pytest
from playwright.async_api import Page, expect

from pages.channel_page import ChannelPage
from pages.home_page import HomePage
from utils.screenshot_utils import capture_full_page


@pytest.mark.e2e
@pytest.mark.smoke
@pytest.mark.asyncio
async def test_home_page_loads_successfully(page: Page):
    """Главная страница должна загружаться и отображать каналы."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded()

    channels = await home.get_visible_channels()
    assert len(channels) > 0, "На главной странице не найдено карточек каналов"

    categories = await home.get_categories()
    assert len(categories) > 0, "Фильтры категорий не найдены"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_has_channel_names(page: Page):
    """Главная страница должна отображать известные названия каналов."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    channels = await home.get_visible_channels()
    names = [c["name"] for c in channels]
    assert any("Первый канал" in n for n in names), f"Expected 'Первый канал' in {names}"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_card_shows_current_program(page: Page):
    """На карточке видна передача, а не остаток времени («Осталось N мин»)."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await expect(home.card_program("Первый канал"), "Нет текущей передачи").to_have_text(
        re.compile(r"\S")
    )

    card = next(c for c in await home.get_visible_channels() if c["name"] == "Первый канал")
    assert card["program"], f"Передача видна на карточке, но не разобрана: {card}"
    assert not re.match(r"(осталось|ещ[её])\s+\d", card["program"], re.IGNORECASE), (
        f"Вместо передачи — остаток времени: {card}"
    )


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_search_functionality(page: Page):
    """Поиск должен показывать под полем каналы, подходящие под запрос."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await home.search("Первый")
    await expect(home.search_results().first, "Список результатов не появился").to_be_visible()

    names = [result["name"] for result in await home.get_search_results()]
    assert "Первый канал" in names, f"По запросу 'Первый' нет 'Первый канал': {names}"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_search_result_opens_channel(page: Page):
    """Нажатие на результат поиска открывает именно этот канал, а не первый в списке."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await home.search("Мир")
    await expect(home.search_results().nth(1)).to_be_visible()
    names = [result["name"] for result in await home.get_search_results()]
    assert names[0] != "МИР-24", f"Канал стал первым, тест потерял смысл: {names}"
    await home.open_search_result("МИР-24")

    # Заголовок страницы — «МИР-24 прямой эфир»
    await expect(ChannelPage(page).name_heading, "Открылся другой канал").to_contain_text(
        "МИР-24", ignore_case=True
    )


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_screenshot(page: Page):
    """Сделать скриншот главной страницы для визуальной регрессии."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded()

    path = await capture_full_page(page, "home_page")
    assert path.endswith(".png")
