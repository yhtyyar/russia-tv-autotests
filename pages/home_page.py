"""Page Object главной страницы russia-tv.online."""

import re
from typing import TypedDict

from playwright.async_api import Locator, expect
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from core.base_page import BasePage
from utils.antibot import skip_if_antibot


class ChannelInfo(TypedDict):
    """Канал и передача, которая на нём идёт (пустая строка, если сайт её не показал)."""

    name: str
    program: str


class FooterLinkInfo(TypedDict):
    """Информация о ссылке в футере."""

    text: str
    href: str


class HomePage(BasePage):
    """Page Object главной страницы russia-tv.online."""

    @property
    def path(self) -> str:
        return "/"

    # Селекторы на основе реального russia-tv.online SPA (Nuxt + Tailwind)
    _CHANNEL_CARDS = "a[href*='region=']"
    _CHANNEL_NAME = "[data-test='channel-name']"
    _CARD_PROGRAM = "[data-test='active-program-title']"
    _SEARCH_INPUT = "input[placeholder*='название телеканала']"
    LOAD_MORE = "button:has-text('Загрузить еще')"
    _FOOTER_LINKS = "footer a"
    # Жанровые категории (Популярное, Все, Эфирные, Фильмы, Детям, Музыка, ...). Тег не указан намеренно:
    # летом 2026 это был <li>, в декабре 2026 стал <div>, а data-test остался прежним.
    _CATEGORY_BUTTONS = "[data-test='category-button']"
    # Результаты поиска — выпадающий список под полем; карточки на странице поиск не фильтрует.
    _SEARCH_RESULTS = "button[data-test='channel-name-button']"
    EMPTY_STATE = "[data-test='channel-search-empty']"
    _FAVORITE_BUTTON = "button[data-test^='favorite-']"
    # Закрашенная звезда. По data-test судить нельзя: favorite-add меняется на favorite-remove
    # только после перезагрузки, а значок — сразу.
    _FAVORITE_ICON_ON = "use[href='#favorite']"
    _REGION_INPUT = "[data-test='region-search'] input"
    _REGION_OPTIONS = "button[data-test^='region-']"
    _MOBILE_SEARCH_BUTTON = "button[aria-label='Поиск по каналам']"
    _MOBILE_SEARCH_CLOSE = "button[aria-label='Закрыть меню'], button[aria-label='Закрыть'], [class*='search-overlay'] button:first-child"
    _MOBILE_SEARCH_INPUT = "input[aria-label='Поиск по каналам']"
    _BURGER_MENU_BUTTON = "button[aria-label='Открыть меню']"
    _BURGER_MENU_CLOSE = "button[aria-label='Закрыть меню']"
    _BURGER_MENU_ITEMS = "header ~ nav a, [role='dialog'] a, .menu a, [class*='drawer'] a, nav a"
    _BURGER_MENU_OVERLAY = "[class*='drawer'], [role='dialog'], nav, [class*='menu-overlay']"
    # Клиентский фильтр поиска срабатывает с задержкой. Ждать по времени нужно только там,
    # где проверяется ОТСУТСТВИЕ изменения (пустое состояние не появилось): у такого
    # события нет сигнала, которого можно дождаться через expect.
    SEARCH_DEBOUNCE_MS = 1000

    async def expect_channels_loaded(self, timeout: int = 30000) -> None:
        """Ожидание появления карточек каналов.

        Args:
            timeout: Максимальное время ожидания в миллисекундах.
        """
        await expect(self.page.locator(self._CHANNEL_CARDS).first).to_be_visible(timeout=timeout)

    async def get_visible_channels(self) -> list[ChannelInfo]:
        """Получить список видимых карточек каналов.

        Returns:
            Список ChannelInfo с данными каналов.
        """
        # Поля берём по data-test, а не по номеру строки: над передачей появляется «Осталось N мин».
        channels: list[ChannelInfo] = await self.visible_channel_cards().evaluate_all(
            """(cards, [name, program]) => {
                const text = (card, selector) => card.querySelector(selector)?.textContent.trim() ?? "";
                return cards.map(card => ({name: text(card, name), program: text(card, program)}));
            }""",
            [self._CHANNEL_NAME, self._CARD_PROGRAM],
        )
        return channels

    def visible_channel_cards(self) -> Locator:
        """Локатор видимых карточек каналов (скрытые фильтром не входят) — для expect."""
        return self.page.locator(self._CHANNEL_CARDS).filter(visible=True)

    def channel_card(self, name: str) -> Locator:
        """Локатор карточки канала по точному названию.

        Args:
            name: Название канала, как на карточке (например, 'Первый канал').
        """
        exact = re.compile(rf"^\s*{re.escape(name)}\s*$")
        return self.visible_channel_cards().filter(
            has=self.page.locator(self._CHANNEL_NAME, has_text=exact)
        )

    def card_program(self, name: str) -> Locator:
        """Локатор текущей передачи на карточке; текст появляется чуть позже самой карточки.

        Args:
            name: Точное название канала.
        """
        return self.channel_card(name).locator(self._CARD_PROGRAM)

    async def toggle_favorite(self, channel: str) -> None:
        """Нажать на звезду карточки: добавить канал в избранное или убрать из него.

        Args:
            channel: Точное название канала.
        """
        await self.channel_card(channel).locator(self._FAVORITE_BUTTON).click()

    def favorite_mark(self, channel: str) -> Locator:
        """Локатор закрашенной звезды канала: 1 элемент — в избранном, 0 — нет.

        Args:
            channel: Точное название канала.
        """
        return (
            self.channel_card(channel)
            .locator(self._FAVORITE_BUTTON)
            .locator(self._FAVORITE_ICON_ON)
        )

    @property
    def region_input(self) -> Locator:
        """Локатор поля выбора региона (десктоп); текущий регион — в его placeholder."""
        return self.page.locator(self._REGION_INPUT)

    async def select_region(self, name: str) -> None:
        """Выбрать регион: ввести название, нажать на подсказку и дождаться перехода.

        Сайт сам перезагружает главную с ``?region=N``; если не дождаться, следующий переход
        теста прервётся (net::ERR_ABORTED).

        Args:
            name: Полное название региона, как в списке (например, 'Татарстан, Респ.').
        """
        await self.region_input.fill(name)
        exact = re.compile(rf"^\s*{re.escape(name)}\s*$")
        option = self.page.locator(self._REGION_OPTIONS, has_text=exact)
        region_id = (await option.get_attribute("data-test") or "").removeprefix("region-")
        await option.click()
        await self.page.wait_for_url(
            re.compile(rf"[?&]region={region_id}$"), wait_until="domcontentloaded"
        )
        await skip_if_antibot(self.page)

    async def wait_search_debounce(self) -> None:
        """Выждать окно debounce поиска перед проверкой, что что-то НЕ изменилось."""
        await self.page.wait_for_timeout(self.SEARCH_DEBOUNCE_MS)

    async def get_categories(self) -> list[str]:
        """Получить список названий жанровых категорий со страницы.

        Returns:
            Список текстовых меток категорий (например, ['Популярное', 'Все', 'Спорт', ...]).
        """
        items = await self.page.locator(self._CATEGORY_BUTTONS).all()
        names: list[str] = []
        for item in items:
            clean = ((await item.text_content()) or "").strip()
            if clean and clean not in names:
                names.append(clean)
        return names

    async def select_category(self, name: str) -> None:
        """Клик по кнопке жанровой категории для фильтрации каналов.

        Args:
            name: Название категории для выбора (например, 'Спорт').
        """
        await self.page.locator(self._CATEGORY_BUTTONS, has_text=name).first.click()

    @property
    def search_input(self) -> Locator:
        """Локатор поля поиска на главной (десктоп)."""
        return self.page.locator(self._SEARCH_INPUT)

    async def search(self, query: str) -> None:
        """Ввести поисковый запрос и нажать Enter.

        Args:
            query: Текст для ввода в поиск.
        """
        await self.search_input.fill(query)
        await self.search_input.press("Enter")

    def search_results(self) -> Locator:
        """Локатор видимых строк выпадающего списка с результатами поиска — для expect."""
        return self.page.locator(self._SEARCH_RESULTS).filter(visible=True)

    async def get_search_results(self) -> list[ChannelInfo]:
        """Получить результаты поиска. Вызывать после ожидания ``search_results()``.

        Returns:
            Список ChannelInfo. В строке результата два элемента channel-name: канал и передача.
        """
        results: list[ChannelInfo] = await self.search_results().evaluate_all(
            """(rows, name) => rows.map(row => {
                const texts = [...row.querySelectorAll(name)].map(e => e.textContent.trim());
                return {name: texts[0] ?? "", program: texts[1] ?? ""};
            })""",
            self._CHANNEL_NAME,
        )
        return results

    async def open_search_result(self, name: str) -> None:
        """Нажать на строку результата с точным названием и дождаться страницы канала.

        Args:
            name: Название канала, как в списке результатов.
        """
        exact = re.compile(rf"^\s*{re.escape(name)}\s*$")
        row = self.search_results().filter(
            has=self.page.locator(self._CHANNEL_NAME, has_text=exact)
        )
        await row.first.click()
        await self.page.wait_for_url(
            re.compile(r"/[^/?]+\?region=\d+$"), wait_until="domcontentloaded"
        )
        await skip_if_antibot(self.page)

    async def is_search_visible(self, timeout: int = 5000) -> bool:
        """Дождаться появления поля поиска и сообщить, видно ли оно.

        Args:
            timeout: Сколько ждать появления поля, мс.

        Returns:
            True, если поле поиска стало видимым за timeout.
        """
        try:
            await self.search_input.first.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError:
            return False
        return True

    async def click_load_more(self) -> None:
        """Клик по кнопке «Показать ещё», если она есть."""
        if await self.is_element_visible(self.LOAD_MORE):
            await self.click(self.LOAD_MORE)

    async def get_footer_links(self) -> list[FooterLinkInfo]:
        """Получить все ссылки футера с текстом и href.

        Returns:
            Список FooterLinkInfo с ключами 'text' и 'href'.
        """
        links = await self.page.locator(self._FOOTER_LINKS).all()
        result: list[FooterLinkInfo] = []
        for link in links:
            text = await link.text_content() or ""
            href = await link.get_attribute("href") or ""
            result.append({"text": text.strip(), "href": href})
        return result

    async def open_mobile_search(self) -> None:
        """Открыть поисковый overlay на мобильном устройстве (tap по иконке лупы)."""
        btn = self.page.locator(self._MOBILE_SEARCH_BUTTON).first
        if not await btn.is_visible():
            raise RuntimeError("Кнопка открытия поиска не найдена или не видна")
        await btn.tap()
        # Ждём появления input в overlay
        await expect(self.page.locator(self._MOBILE_SEARCH_INPUT).first).to_be_visible(
            timeout=10000
        )

    async def close_mobile_search(self) -> None:
        """Закрыть поисковый overlay на мобильном (ESC или кнопка закрытия)."""
        close_btn = self.page.locator(self._MOBILE_SEARCH_CLOSE).first
        if await close_btn.is_visible():
            await close_btn.tap()
        else:
            await self.page.keyboard.press("Escape")
        await expect(self.page.locator(self._MOBILE_SEARCH_INPUT).first).to_be_hidden(timeout=5000)

    async def is_mobile_search_overlay_visible(self) -> bool:
        """Проверить, открыт ли поисковый overlay на мобильном: видно ли его поле ввода.

        Returns:
            True, если overlay виден.
        """
        return await self.page.locator(self._MOBILE_SEARCH_INPUT).first.is_visible()

    async def open_burger_menu(self) -> None:
        """Открыть бургер-меню на мобильном устройстве."""
        btn = self.page.locator(self._BURGER_MENU_BUTTON).first
        if not await btn.is_visible():
            raise RuntimeError("Бургер-меню не найдено или не видно")
        await btn.tap()
        await expect(self.page.locator(self._BURGER_MENU_CLOSE).first).to_be_visible(timeout=5000)

    async def close_burger_menu(self) -> None:
        """Закрыть бургер-меню (ESC или tap вне меню)."""
        close_btn = self.page.locator(self._BURGER_MENU_CLOSE).first
        if await close_btn.is_visible():
            await close_btn.tap()
        else:
            await self.page.keyboard.press("Escape")
        await expect(close_btn).to_be_hidden(timeout=5000)

    async def is_burger_menu_open(self) -> bool:
        """Проверить, открыто ли бургер-меню.

        Returns:
            True, если меню открыто.
        """
        overlay = self.page.locator(self._BURGER_MENU_OVERLAY)
        if await overlay.count() == 0:
            overlay = self.page.locator("nav")
        return await overlay.first.is_visible()

    async def get_menu_items(self) -> list[dict[str, str]]:
        """Получить пункты бургер-меню.

        Returns:
            Список словарей с 'text' и 'href'.
        """
        items = await self.page.locator(self._BURGER_MENU_ITEMS).all()
        result: list[dict[str, str]] = []
        for item in items:
            text = await item.text_content() or ""
            href = await item.get_attribute("href") or ""
            result.append({"text": text.strip(), "href": href})
        return result

    async def click_first_channel(self) -> None:
        """Клик (tap) по первой карточке канала на мобильном."""
        cards = self.page.locator(self._CHANNEL_CARDS)
        if await cards.count() == 0:
            raise RuntimeError("Карточки каналов не найдены")
        first = cards.first
        if await first.is_visible():
            # На touch-устройствах используем tap вместо click
            await first.tap()
            # Навигация в SPA происходит асинхронно — ждём смены URL на канал
            await self.page.wait_for_url("**region=**", timeout=10000)
            await skip_if_antibot(self.page)
        else:
            raise RuntimeError("Первая карточка канала не видна")

    async def is_empty_state_visible(self) -> bool:
        """Проверить, видно ли сообщение «нет результатов».

        Returns:
            True, если элемент пустого состояния виден.
        """
        return await self.is_element_visible(self.EMPTY_STATE)
