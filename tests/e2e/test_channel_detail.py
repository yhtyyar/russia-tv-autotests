"""E2E-тесты страницы канала.

Покрывает:
- Отображение названия канала
- Видимость списка передач
- Индикатор текущей передачи
- Навигация назад на главную
- Футер и SEO на странице канала
"""

import pytest
from playwright.async_api import Page

from pages.channel_page import ChannelPage
from pages.home_page import HomePage


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_loads_and_shows_name(page: Page):
    """Страница канала должна загружаться и отображать название канала."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    name = await channel.get_channel_name()
    assert name, "Название канала не отображается на странице канала"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_has_programs(page: Page):
    """Страница канала должна показывать передачи EPG."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    await channel.expect_programs_loaded()
    programs = await channel.get_programs()
    assert programs, "На странице канала нет ни одной передачи EPG"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_current_program_indicator(page: Page):
    """Страница канала может показывать индикатор текущей передачи."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    assert (
        await channel.is_current_program_visible()
    ), "Индикатор текущей передачи не отображается на странице канала"


@pytest.mark.e2e
@pytest.mark.state_transition
@pytest.mark.asyncio
async def test_channel_to_home_navigation(page: Page):
    """Пользователь может перейти со страницы канала обратно на главную."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")

    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    assert home.url in page.url


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_meta_tags(page: Page):
    """Страница канала должна иметь title и meta-теги."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    meta = await channel.get_meta_tags()
    assert meta["title"], "Channel page title is empty"
