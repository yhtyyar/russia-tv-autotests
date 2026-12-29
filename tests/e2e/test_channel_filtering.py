"""E2E-тесты фильтрации каналов по категориям."""

import pytest
from playwright.async_api import Page, expect

from pages.home_page import HomePage


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_filter_by_category_shows_results(page: Page):
    """Выбор категории 'Спорт' должен показывать только каналы этой категории."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    categories = await home.get_categories()
    assert len(categories) > 0, "На главной странице не найдено ни одной категории"
    assert "Спорт" in categories, f"Ожидалась категория 'Спорт', получено: {categories}"

    before = await home.get_visible_channels()

    await home.select_category("Спорт")
    # Ждём смены состава, а не числа карточек: спортивный канал остался, общий ушёл
    await expect(home.channel_card("Первый канал")).to_have_count(0)
    await expect(home.channel_card("Матч ТВ")).to_be_visible()

    after = await home.get_visible_channels()
    assert len(after) > 0, "После выбора категории 'Спорт' список каналов пуст"
    assert len(after) < len(before), (
        f"Выбор категории не отфильтровал список: было {len(before)}, стало {len(after)}"
    )
