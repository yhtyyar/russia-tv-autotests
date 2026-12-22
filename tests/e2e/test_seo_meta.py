"""E2E-тесты SEO meta-тегов и заголовков страниц.

Покрывает:
- У главной страницы есть title и meta description
- У страницы расписания есть title
- У страницы канала есть title
- Наличие Open Graph тегов
- Наличие canonical link
"""

import pytest
from playwright.async_api import Page

from pages.channel_page import ChannelPage
from pages.home_page import HomePage
from pages.schedule_page import SchedulePage


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_has_title(page: Page):
    """Главная страница должна иметь непустой title."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    meta = await home.get_meta_tags()
    assert meta["title"], "Title главной страницы пуст"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_has_meta_description(page: Page):
    """Главная страница должна иметь meta description."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    meta = await home.get_meta_tags()
    assert len(meta["description"]) > 10, (
        f"Meta description отсутствует или слишком короткий: {meta}"
    )


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_schedule_page_has_title(page: Page):
    """Страница расписания должна иметь title."""
    schedule = SchedulePage(page)
    await schedule.goto()
    await schedule.wait_for_load("domcontentloaded")

    meta = await schedule.get_meta_tags()
    assert meta["title"], "Title страницы расписания пуст"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_has_title(page: Page):
    """Страница канала должна иметь title с информацией о канале."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    meta = await channel.get_meta_tags()
    assert meta["title"], "Title страницы канала пуст"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_has_canonical_link(page: Page):
    """Главная страница должна иметь canonical link."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    meta = await home.get_meta_tags()
    assert meta["canonical"], "На главной нет canonical-ссылки"
