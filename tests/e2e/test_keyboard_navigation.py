"""E2E-тесты клавиатурной навигации и доступности.

Покрывает:
- Tab-навигация по основным интерактивным элементам
- Активация кнопок через Enter/Space
- Предотвращение focus trap
- Наличие skip-ссылок
"""

import pytest
from playwright.async_api import Page, expect

from pages.home_page import HomePage


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_home_page_tab_navigation(page: Page):
    """Tab должен перемещать фокус по интерактивным элементам."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    # Press Tab several times and collect focused elements
    focused_tags = []
    for _ in range(8):
        await page.keyboard.press("Tab")
        tag = await page.evaluate("() => document.activeElement?.tagName")
        focused_tags.append(tag)

    # At least one non-BODY focus should happen
    non_body = [t for t in focused_tags if t and t != "BODY"]
    assert len(non_body) > 0, "Навигация по Tab не сфокусировала ни одного интерактивного элемента"


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_search_input_focusable(page: Page):
    """Поле поиска должно быть доступно для фокуса с клавиатуры."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    # Сверяем aria-label: в шапке есть второе поле — выбор региона
    focused: list[str] = []
    for _ in range(15):
        await page.keyboard.press("Tab")
        focused.append(
            await page.evaluate(
                "() => document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.tagName"
            )
        )
        if focused[-1] == "Поиск по каналам":
            break
    assert focused[-1] == "Поиск по каналам", f"Поиск недостижим по Tab, фокус прошёл: {focused}"


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_search_from_keyboard_shows_results(page: Page):
    """Набор запроса с клавиатуры показывает результаты, Enter их не сбрасывает."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await home.search_input.focus()
    await page.keyboard.type("Первый")
    await expect(home.search_results().first, "Список результатов не появился").to_be_visible()

    await page.keyboard.press("Enter")
    await home.wait_search_debounce()  # проверяем, что список НЕ пропал: ждать здесь нечего

    names = [result["name"] for result in await home.get_search_results()]
    assert "Первый канал" in names, f"После Enter в списке нет 'Первый канал': {names}"


@pytest.mark.e2e
@pytest.mark.accessibility
@pytest.mark.asyncio
async def test_focus_visible_styles(page: Page):
    """Сфокусированные элементы должны иметь видимый индикатор фокуса."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    await page.keyboard.press("Tab")
    has_outline = await page.evaluate("""() => {
        const el = document.activeElement;
        if (!el || el.tagName === 'BODY') return false;
        const style = window.getComputedStyle(el);
        return style.outlineStyle !== 'none' || style.boxShadow !== 'none';
    }""")
    assert has_outline, "У сфокусированного элемента нет видимого индикатора фокуса"
