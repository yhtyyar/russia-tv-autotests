"""Performance budget: время ответа страниц (анализ граничных значений).

Бюджеты: главная < 2.0 s, расписание < 2.5 s (connect + TTFB + загрузка тела).
Время ответа заглушки anti-bot не измеряется — фикстура ``fetch`` пропускает такой тест.
"""

import pytest

from tests.integration.conftest import Fetch

pytestmark = [pytest.mark.integration, pytest.mark.performance, pytest.mark.asyncio]


@pytest.mark.parametrize(
    ("path", "budget_s"),
    [("/", 2.0), ("/epg", 2.5)],
    ids=["home-2.0s", "epg-2.5s"],
)
async def test_page_load_time_within_budget(fetch: Fetch, path: str, budget_s: float):
    """Страница укладывается в бюджет времени ответа."""
    response = await fetch(path)
    assert response.status_code == 200, f"{path}: статус {response.status_code}"
    elapsed = response.elapsed.total_seconds()
    assert elapsed < budget_s, f"{path}: {elapsed:.2f}s превышает бюджет {budget_s}s"


async def test_home_page_has_cache_headers(fetch: Fetch):
    """У главной есть Cache-Control или ETag — иначе каждый визит грузит всё заново."""
    response = await fetch("/")
    assert response.headers.get("cache-control") or response.headers.get("etag"), (
        f"Нет cache-заголовков, получены: {dict(response.headers)}"
    )
