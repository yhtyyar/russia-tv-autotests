"""Компонентные тесты Page Object на HTML-фикстурах.

Проверяют логику фреймворка (разбор карточек, дедупликацию, ожидания)
отдельно от состояния живого сайта.
"""

import pytest
from playwright.async_api import Page, expect

import allure
from pages.channel_page import ChannelPage
from pages.home_page import HomePage

pytestmark = [pytest.mark.component, pytest.mark.asyncio, allure.feature("Компонентные тесты POM")]


@allure.story("HomePage")
async def test_channel_cards_parsed_into_name_and_program(site: Page):
    """«Осталось N мин» не попадает в название передачи; у карточки без передачи она пустая."""
    home = HomePage(site)
    await home.goto()
    await home.expect_channels_loaded(timeout=5000)

    channels = await home.get_visible_channels()

    assert channels == [
        {"name": "Первый канал HD", "program": "Повтор"},
        {"name": "Первый канал", "program": "Новости"},
        {"name": "Россия-1", "program": "Вести"},
        {"name": "Матч ТВ", "program": ""},
    ], f"Неверный разбор карточек: {channels}"
    await expect(home.card_program("Первый канал")).to_have_text("Новости")


@allure.story("HomePage")
async def test_category_names_trimmed_and_deduplicated(site: Page):
    home = HomePage(site)
    await home.goto()

    assert await home.get_categories() == ["Популярное", "Все", "Спорт"]


@allure.story("HomePage")
async def test_footer_links_have_text_and_href(site: Page):
    home = HomePage(site)
    await home.goto()

    assert await home.get_footer_links() == [
        {"text": "Вопросы и ответы", "href": "/faq/"},
        {"text": "Пользовательское соглашение", "href": "/terms-of-use"},
    ]


@allure.story("Поиск")
async def test_search_lists_results_and_keeps_cards(site: Page):
    """Результаты появляются с задержкой в списке под полем; карточки на странице не меняются."""
    home = HomePage(site)
    await home.goto()

    await home.search("рос")

    await expect(home.search_results()).to_have_count(1)
    assert await home.get_search_results() == [{"name": "Россия-1", "program": "Вести"}]
    await expect(home.visible_channel_cards()).to_have_count(4)
    assert not await home.is_empty_state_visible(), "Пустое состояние при найденном канале"


@allure.story("Поиск")
async def test_search_result_without_program(site: Page):
    """В строке результата может не быть передачи."""
    home = HomePage(site)
    await home.goto()

    await home.search("матч")

    await expect(home.search_results()).to_have_count(1)
    assert await home.get_search_results() == [{"name": "Матч ТВ", "program": ""}]


@allure.story("Поиск")
async def test_open_search_result_picks_exact_name(site: Page):
    """Открывается канал с точным названием, хотя первым в списке стоит похожий."""
    home = HomePage(site)
    await home.goto()
    await home.search("первый")
    await expect(home.search_results()).to_have_count(2)

    await home.open_search_result("Первый канал")

    assert site.url.endswith("/1kanal?region=1"), f"Открыт другой канал: {site.url}"
    await expect(ChannelPage(site).name_heading).to_contain_text("Первый канал")


@allure.story("Поиск")
async def test_search_without_matches_shows_empty_state(site: Page):
    home = HomePage(site)
    await home.goto()

    await home.search("<script>alert(1)</script>")

    await expect(site.locator(home.EMPTY_STATE)).to_be_visible()
    await expect(home.search_results()).to_have_count(0)


@allure.story("Избранное")
async def test_favorite_mark_follows_icon_not_data_test(site: Page):
    """Звезда закрашивается сразу, хотя data-test до перезагрузки остаётся favorite-add."""
    home = HomePage(site)
    await home.goto()

    await home.toggle_favorite("Первый канал")

    await expect(home.favorite_mark("Первый канал")).to_have_count(1)
    await expect(home.favorite_mark("Россия-1")).to_have_count(0)
    await expect(site.locator("[data-test='favorite-remove']")).to_have_count(0)

    await home.goto()
    await expect(home.favorite_mark("Первый канал")).to_have_count(1)


@allure.story("Регион")
async def test_select_region_waits_for_site_navigation(site: Page):
    """Сайт перезагружает главную сам: следующий переход сразу после выбора не должен прерваться."""
    home = HomePage(site)
    await home.goto()

    await home.select_region("Татарстан, Респ.")

    assert site.url.endswith("/?region=16"), f"Переход не завершён: {site.url}"
    await expect(home.region_input).to_have_attribute("placeholder", "Татарстан, Респ.")
    await home.goto()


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


@allure.story("HomePage")
async def test_search_is_not_silently_healed_when_selector_breaks(site: Page):
    """Сменился placeholder — PO честно сообщает «поля нет», а не подставляет другой элемент."""
    home = HomePage(site)
    await home.goto()
    assert await home.is_search_visible(timeout=1000)

    await site.locator("[data-test='channel-search'] input").evaluate(
        "e => e.placeholder = 'Поиск'"
    )

    assert not await home.is_search_visible(timeout=300)
