"""E2E-тесты избранных каналов: звезда на карточке и сохранение выбора."""

import re

import pytest
from playwright.async_api import Page, expect

from pages.home_page import HomePage

CHANNEL = "Первый канал"
OTHER_CHANNEL = "Россия-1"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_favorite_channel_survives_reload(page: Page):
    """Канал, добавленный в избранное, остаётся в нём после перезагрузки; соседний не затронут."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    await expect(home.channel_card(OTHER_CHANNEL)).to_be_visible()
    await expect(home.favorite_mark(CHANNEL), "Канал уже в избранном у нового гостя").to_have_count(
        0
    )

    await home.toggle_favorite(CHANNEL)
    await expect(home.favorite_mark(CHANNEL), "Звезда не закрасилась после нажатия").to_have_count(
        1
    )
    await expect(page, "Нажатие на звезду открыло канал").to_have_url(home.url)

    await home.goto()
    await expect(
        home.favorite_mark(CHANNEL), "После перезагрузки канал пропал из избранного"
    ).to_have_count(1)
    await expect(
        home.favorite_mark(OTHER_CHANNEL), "В избранное попал канал, который не выбирали"
    ).to_have_count(0)


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_favorite_channel_can_be_removed(page: Page):
    """Повторное нажатие на звезду убирает канал из избранного, в том числе после перезагрузки."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    await home.toggle_favorite(CHANNEL)
    await expect(home.favorite_mark(CHANNEL)).to_have_count(1)
    await home.goto()
    await expect(home.favorite_mark(CHANNEL)).to_have_count(1)

    await home.toggle_favorite(CHANNEL)
    await expect(home.favorite_mark(CHANNEL), "Звезда осталась закрашенной").to_have_count(0)

    await home.goto()
    # Передача появляется позже карточки: к этому моменту сайт уже расставил звёзды
    await expect(home.card_program(CHANNEL)).to_have_text(re.compile(r"\S"))
    await expect(
        home.favorite_mark(CHANNEL), "После перезагрузки канал вернулся в избранное"
    ).to_have_count(0)
