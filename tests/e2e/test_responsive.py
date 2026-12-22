"""E2E-тесты адаптивного дизайна для russia-tv.online."""

import pytest
from playwright.async_api import Page

from pages.home_page import HomePage


@pytest.mark.e2e
@pytest.mark.responsive
@pytest.mark.asyncio
async def test_home_page_mobile_viewport(page: Page):
    """Сайт должен корректно отображаться на мобильном вьюпорте без горизонтального скролла."""
    await page.set_viewport_size({"width": 375, "height": 667})

    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded()

    channels = await home.get_visible_channels()
    assert len(channels) > 0, "На мобильном не загрузились каналы"

    has_horizontal_scroll = await page.evaluate(
        "() => document.body.scrollWidth > window.innerWidth"
    )
    assert not has_horizontal_scroll, "На мобильном вьюпорте появился горизонтальный скролл"


@pytest.mark.e2e
@pytest.mark.responsive
@pytest.mark.asyncio
async def test_home_page_tablet_viewport(page: Page):
    """Сайт должен корректно отображаться на планшетном вьюпорте."""
    await page.set_viewport_size({"width": 768, "height": 1024})

    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded()

    channels = await home.get_visible_channels()
    assert len(channels) > 0, "На планшете не загрузились каналы"


@pytest.mark.e2e
@pytest.mark.responsive
@pytest.mark.asyncio
async def test_mobile_viewport_no_horizontal_scroll(page: Page):
    """Мобильный вьюпорт не должен иметь горизонтального скролла после загрузки."""
    await page.set_viewport_size({"width": 375, "height": 667})

    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded()

    has_horizontal_scroll = await page.evaluate(
        "() => document.body.scrollWidth > window.innerWidth"
    )
    assert not has_horizontal_scroll, "На мобильном вьюпорте появился горизонтальный скролл"
