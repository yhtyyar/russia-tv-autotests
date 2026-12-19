"""Компонентные тесты Page Object и self-healing локаторов на HTML-фикстурах.

Проверяют логику фреймворка (разбор карточек, дедупликацию, ожидания, лечение
локаторов) отдельно от состояния живого сайта.
"""

import pytest
from playwright.async_api import Page, expect

import allure
from core.self_healing import CssPartialMatchFallback, SelfHealingLocator, TextContentFallback
from pages.channel_page import ChannelPage
from pages.home_page import HomePage

pytestmark = [pytest.mark.component, pytest.mark.asyncio, allure.feature("Компонентные тесты POM")]


@allure.story("HomePage")
async def test_channel_cards_parsed_into_name_and_program(site: Page):
    """Карточка канала: первая строка — текущая передача, последняя — название канала."""
    home = HomePage(site)
    await home.goto()
    await home.expect_channels_loaded(timeout=5000)

    channels = await home.get_visible_channels()

    assert channels == [
        {"name": "Первый канал", "program": "Новости"},
        {"name": "Россия 1", "program": "Вести"},
        {"name": "Матч ТВ", "program": "Футбол. Live"},
    ], f"Неверный разбор карточек: {channels}"


@allure.story("HomePage")
async def test_category_names_trimmed_and_deduplicated(site: Page):
    home = HomePage(site)
    await home.goto()

    assert await home.get_category_names() == ["Популярное", "Все", "Спорт"]


@allure.story("HomePage")
async def test_footer_links_have_text_and_href(site: Page):
    home = HomePage(site)
    await home.goto()

    assert await home.get_footer_links() == [
        {"text": "Вопросы и ответы", "href": "/faq/"},
        {"text": "Пользовательское соглашение", "href": "/terms-of-use"},
    ]


@allure.story("Поиск")
async def test_search_filters_cards_after_debounce(site: Page):
    """Фильтр срабатывает с задержкой: ждём результат через expect, без фиксированной паузы."""
    home = HomePage(site)
    await home.goto()

    await home.search("матч")

    await expect(home.visible_channel_cards()).to_have_count(1)
    assert await home.get_visible_channels() == [{"name": "Матч ТВ", "program": "Футбол. Live"}]
    assert not await home.is_empty_state_visible(), "Пустое состояние при найденном канале"


@allure.story("Поиск")
async def test_search_without_matches_shows_empty_state(site: Page):
    home = HomePage(site)
    await home.goto()

    await home.search("<script>alert(1)</script>")

    await expect(site.locator(home.EMPTY_STATE)).to_be_visible()
    await expect(home.visible_channel_cards()).to_have_count(0)


@allure.story("Cookie-баннер")
async def test_accept_cookies_hides_banner(site: Page):
    home = HomePage(site)
    await home.goto()
    assert await home.is_cookie_banner_visible(), "Баннер не показан при первом визите"

    await home.accept_cookies()

    await expect(site.locator(home.COOKIE_BANNER)).to_be_hidden()


@allure.story("SEO")
async def test_meta_tags_extracted(site: Page):
    home = HomePage(site)
    await home.goto()

    meta = await home.get_meta_tags()

    assert meta == {
        "title": "Телепрограмма передач на сегодня",
        "description": "Программа передач всех каналов",
        "og_title": "Телепрограмма",
        "og_description": "",
        "og_image": "",
        "canonical": "https://russia-tv.online/",
    }


@allure.story("ChannelPage")
async def test_channel_page_name_and_programs(site: Page):
    channel = ChannelPage(site, slug="1kanal")
    await channel.goto()

    assert (await channel.get_channel_name()).strip() == "Первый канал"
    assert await channel.is_current_program_visible(), "Нет блока текущей передачи"
    assert await channel.get_programs() == [
        {"time": "06:00", "title": "Доброе утро"},
        {"time": "09:00", "title": "Новости"},
    ]


@allure.story("Self-healing локаторы")
async def test_explicit_fallback_used_when_primary_is_broken(site: Page):
    await HomePage(site).goto()

    locator = await SelfHealingLocator(
        site, "input[data-test='renamed-search']", fallbacks=["header input"]
    ).find(timeout=300)

    await expect(locator).to_have_attribute("placeholder", "Введите название телеканала")


@allure.story("Self-healing локаторы")
async def test_partial_attribute_strategy_heals_changed_value(site: Page):
    """Значение атрибута изменилось («название» → «Введите название») — лечится частичным совпадением.

    Регрессия: раньше стратегия собирала из селектора невалидный CSS и падала с ошибкой.
    """
    await HomePage(site).goto()

    locator = await SelfHealingLocator(
        site, "input[placeholder='название телеканала']", strategies=[CssPartialMatchFallback()]
    ).find(timeout=300)

    await expect(locator).to_have_attribute("placeholder", "Введите название телеканала")


@allure.story("Self-healing локаторы")
async def test_text_strategy_returns_element_not_document_root(site: Page):
    """Лечение по тексту возвращает саму кнопку, а не <html>, который тоже «содержит» текст."""
    await HomePage(site).goto()

    locator = await SelfHealingLocator(
        site, "button[aria-label='Согласен']", strategies=[TextContentFallback()]
    ).find(timeout=300)

    assert await locator.evaluate("el => el.tagName") == "BUTTON"
