"""Тесты граничных случаев поиска с использованием разбиения на эквивалентные классы + предугадывание ошибок.

Данные загружаются из test_data/search_queries.json — добавляй новые кейсы
без изменения кода.
"""

import json
from pathlib import Path

import pytest
from allure_commons.types import Severity
from playwright.async_api import Page, expect

import allure
from pages.home_page import HomePage
from test_data.factories import SearchQueryFactory

_DATA_PATH = Path(__file__).parent.parent.parent / "test_data" / "search_queries.json"
_search_cases = json.loads(_DATA_PATH.read_text(encoding="utf-8"))["cases"]
_search_params = [
    pytest.param(c["query"], c["should_have_results"], id=c["id"]) for c in _search_cases
]

# Random valid queries from factory for exploratory testing
_random_valid_queries = SearchQueryFactory.build_batch(
    3, category="валидный", should_have_results=True
)
for q in _random_valid_queries:
    _search_params.append(pytest.param(q["query"], q["should_have_results"], id=f"faker_{q['id']}"))


@pytest.mark.e2e
@pytest.mark.parametrize("query,should_have_results", _search_params)
@pytest.mark.asyncio
@allure.feature("Поиск")
@allure.story("Эквивалентное разбиение + граничные значения")
@allure.severity(Severity.NORMAL)
async def test_search_equivalence_partitioning(page: Page, query: str, should_have_results: bool):
    """Поиск с различными разбиениями входных данных."""
    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    if not await home.is_search_visible():
        pytest.skip("Search input not visible")

    await home.search(query)

    if should_have_results:
        # Проверяем отсутствие события — нужно окно наблюдения, дождаться нечего
        await home.wait_search_debounce()
        assert (
            not await home.is_empty_state_visible()
        ), f"Запрос '{query}' неожиданно показал пустой результат"
    else:
        await expect(
            page.locator(home.EMPTY_STATE), f"Запрос '{query}' должен показывать пустой результат"
        ).to_be_visible()
