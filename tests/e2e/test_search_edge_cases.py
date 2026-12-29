"""Тесты граничных случаев поиска с использованием разбиения на эквивалентные классы + предугадывание ошибок.

Данные загружаются из test_data/search_queries.json — добавляй новые кейсы
без изменения кода.
"""

import json
from pathlib import Path

import pytest
from playwright.async_api import Page, expect

from pages.home_page import HomePage
from test_data.factories import SearchQueryFactory

_DATA_PATH = Path(__file__).parent.parent.parent / "test_data" / "search_queries.json"
_cases = json.loads(_DATA_PATH.read_text(encoding="utf-8"))["cases"]
_cases += SearchQueryFactory.build_batch(3)


@pytest.mark.e2e
@pytest.mark.parametrize("case", [pytest.param(case, id=case["id"]) for case in _cases])
@pytest.mark.asyncio
async def test_search_equivalence_partitioning(page: Page, case: dict[str, str]):
    """Каждый класс запросов приводит к своему исходу: список, «ничего не найдено» или ничего."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)
    empty_state = page.locator(home.EMPTY_STATE)

    await home.search(case["query"])

    if case["expected"] == "results":
        await expect(home.search_results().first, "Список результатов не появился").to_be_visible()
        await expect(empty_state).to_be_hidden()
        names = [result["name"] for result in await home.get_search_results()]
        assert any(case["match"].lower() in name.lower() for name in names), (
            f"По запросу {case['query']!r} нет канала с {case['match']!r}: {names}"
        )
    elif case["expected"] == "empty":
        await expect(empty_state, "Нет сообщения «ничего не найдено»").to_be_visible()
        await expect(home.search_results()).to_have_count(0)
    else:
        # Проверяем отсутствие события — нужно окно наблюдения, дождаться нечего
        await home.wait_search_debounce()
        await expect(empty_state).to_be_hidden()
        await expect(home.search_results()).to_have_count(0)
        await expect(home.visible_channel_cards().first).to_be_visible()
