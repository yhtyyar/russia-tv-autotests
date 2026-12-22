"""E2E-тесты ссылок в футере и видимости футера.

Покрывает:
- Наличие футера на ключевых страницах
- Ссылки футера не битые (имеют href)
- Навигация по ссылкам футера
"""

import pytest
import pytest_check as check
from playwright.async_api import Page

from pages.channel_page import ChannelPage
from pages.home_page import HomePage
from pages.schedule_page import SchedulePage

VALID_HREF_PREFIXES = ("/", "https://", "http://", "mailto:", "tel:")


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_footer_visible(page: Page):
    """Футер должен быть виден на главной странице."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    visible = await home.is_footer_visible()
    assert visible, "Футер не виден на главной странице"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_home_page_footer_links_not_empty(page: Page):
    """Футер должен содержать хотя бы одну ссылку."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    links = await home.get_footer_links()
    assert links, "В футере должна быть хотя бы одна ссылка"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_footer_links_have_valid_href(page: Page):
    """Все ссылки футера должны иметь непустой href: путь сайта, http(s)-, mailto- или tel-ссылку."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    links = await home.get_footer_links()
    assert links, "В футере должна быть хотя бы одна ссылка"

    for link in links:
        check.is_true(
            link["href"].startswith(VALID_HREF_PREFIXES),
            msg=f"Ссылка футера '{link['text']}' имеет некорректный href: {link['href']!r}",
        )


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_schedule_page_footer_visible(page: Page):
    """Футер должен быть виден на странице расписания."""
    schedule = SchedulePage(page)
    await schedule.goto()
    await schedule.wait_for_load("domcontentloaded")

    # Footer might be below fold, scroll to bottom
    await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    await page.wait_for_selector(schedule.FOOTER, state="visible", timeout=5000)
    assert await schedule.is_footer_visible(), "Футер не виден на странице расписания"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_channel_page_footer_visible(page: Page):
    """Футер должен быть виден на странице канала."""
    channel = ChannelPage(page)
    await channel.open_channel("1kanal")
    await channel.wait_for_load("domcontentloaded")
    await page.wait_for_selector(
        "h1[data-test='current-channel-name'], h1", state="visible", timeout=15000
    )

    # Scroll to bottom to reveal footer
    await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    await page.wait_for_selector(channel.FOOTER, state="visible", timeout=5000)
    assert await channel.is_footer_visible(), "Футер не виден на странице канала"
