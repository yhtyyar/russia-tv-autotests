"""Компонентные тесты мобильных методов HomePage на синтетической разметке (без сайта)."""

import pytest
from playwright.async_api import Page

import allure
from pages.home_page import HomePage

pytestmark = [pytest.mark.component, pytest.mark.asyncio, allure.feature("Компонентные тесты POM")]

MOBILE_HTML = """
<header>
  <button aria-label="Поиск по каналам" onclick="
    document.getElementById('search').hidden = false">Поиск</button>
  <button aria-label="Открыть меню" onclick="
    document.getElementById('menu').hidden = false">Меню</button>
</header>
<div id="search" class="fixed" hidden>
  <input aria-label="Поиск по каналам">
  <button aria-label="Закрыть" onclick="document.getElementById('search').hidden = true">x</button>
</div>
<nav id="menu" hidden>
  <button aria-label="Закрыть меню" onclick="document.getElementById('menu').hidden = true">x</button>
  <a href="/epg">Телепрограмма</a>
</nav>
<a href="/1kanal?region=21">Первый канал</a>
"""


@allure.story("HomePage mobile")
async def test_mobile_search_overlay_opens_and_closes(mobile_page: Page):
    await mobile_page.set_content(MOBILE_HTML)
    home = HomePage(mobile_page)
    assert not await home.is_mobile_search_overlay_visible()

    await home.open_mobile_search()
    assert await home.is_mobile_search_overlay_visible()

    await home.close_mobile_search()
    assert not await home.is_mobile_search_overlay_visible()


@allure.story("HomePage mobile")
async def test_burger_menu_opens_lists_items_and_closes(mobile_page: Page):
    await mobile_page.set_content(MOBILE_HTML)
    home = HomePage(mobile_page)

    await home.open_burger_menu()
    assert await home.is_burger_menu_open()
    assert {"text": "Телепрограмма", "href": "/epg"} in await home.get_menu_items()

    await home.close_burger_menu()
    assert not await home.is_burger_menu_open()


@allure.story("HomePage mobile")
async def test_open_mobile_search_raises_when_button_missing(mobile_page: Page):
    """Нет кнопки — понятная ошибка, а не молчаливый пропуск."""
    await mobile_page.set_content("<header></header>")

    with pytest.raises(RuntimeError, match="поиска не найдена"):
        await HomePage(mobile_page).open_mobile_search()
