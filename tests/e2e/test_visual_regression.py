"""Тесты визуальной регрессии с помощью скриншотов Playwright.

Локальный инструмент для сравнения «до и после»: эталоны в reports/screenshots/baseline/ не хранятся
в репозитории, потому что главная меняется в течение дня (кадры передач, реклама). Сначала снимите
эталон с --update-baselines, затем повторите прогон; без эталона тесты пропускаются.
"""

from pathlib import Path

import pytest
from playwright.async_api import Page

from pages.home_page import HomePage
from utils.image_diff import compare_images

BASELINE_DIR = Path("reports/screenshots/baseline")
ACTUAL_DIR = Path("reports/screenshots/actual")
DIFF_DIR = Path("reports/screenshots/diff")

THRESHOLD = 0.2  # Max allowed pixel diff ratio (20%)


def _ensure_dirs() -> None:
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    ACTUAL_DIR.mkdir(parents=True, exist_ok=True)
    DIFF_DIR.mkdir(parents=True, exist_ok=True)


@pytest.fixture(scope="session", autouse=True)
def _setup_visual_dirs() -> None:
    _ensure_dirs()


@pytest.fixture
async def page_mobile(page: Page):
    """Вернуть страницу, настроенную для мобильного вьюпорта."""
    await page.set_viewport_size({"width": 375, "height": 667})
    yield page


@pytest.mark.e2e
@pytest.mark.visual
@pytest.mark.asyncio
async def test_home_page_desktop_baseline(page: Page, request: pytest.FixtureRequest):
    """Сделать и сравнить скриншот главной страницы на десктопе."""
    baseline = BASELINE_DIR / "home_desktop.png"
    actual = ACTUAL_DIR / "home_desktop.png"

    home = HomePage(page)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    # Mask dynamic elements: time, weather, ads, counters, marquees
    mask_selectors = [
        '[class*="time" i]',
        '[class*="clock" i]',
        '[class*="weather" i]',
        '[class*="ad" i]',
        '[class*="banner" i]',
        '[class*="counter" i]',
        '[class*="marquee" i]',
        '[class*="ticker" i]',
        '[id*="ads" i]',
    ]
    mask_locators = [page.locator(sel) for sel in mask_selectors]

    await page.screenshot(
        path=str(actual),
        full_page=True,
        mask=mask_locators,
        animations="disabled",
    )

    if request.config.getoption("--update-baselines"):
        actual.rename(baseline)
        pytest.skip("Эталон обновлён")

    if not baseline.exists():
        pytest.skip(f"Нет эталона {baseline}: снимите его с --update-baselines и повторите прогон")

    is_match, diff_ratio = compare_images(baseline, actual, THRESHOLD)
    assert is_match, f"Доля отличий {diff_ratio:.2%} превышает порог {THRESHOLD:.0%}"


@pytest.mark.e2e
@pytest.mark.visual
@pytest.mark.asyncio
async def test_home_page_mobile_baseline(page_mobile: Page, request: pytest.FixtureRequest):
    """Сделать и сравнить скриншот главной страницы на мобильном."""
    baseline = BASELINE_DIR / "home_mobile.png"
    actual = ACTUAL_DIR / "home_mobile.png"

    home = HomePage(page_mobile)
    await home.goto()
    await home.expect_channels_loaded(timeout=15000)

    mask_selectors = [
        '[class*="time" i]',
        '[class*="clock" i]',
        '[class*="weather" i]',
        '[class*="ad" i]',
        '[class*="banner" i]',
        '[class*="counter" i]',
        '[class*="marquee" i]',
        '[class*="ticker" i]',
        '[id*="ads" i]',
    ]
    mask_locators = [page_mobile.locator(sel) for sel in mask_selectors]

    await page_mobile.screenshot(
        path=str(actual),
        full_page=True,
        mask=mask_locators,
        animations="disabled",
    )

    if request.config.getoption("--update-baselines"):
        actual.rename(baseline)
        pytest.skip("Эталон обновлён")

    if not baseline.exists():
        pytest.skip(f"Нет эталона {baseline}: снимите его с --update-baselines и повторите прогон")

    is_match, diff_ratio = compare_images(baseline, actual, THRESHOLD)
    assert is_match, f"Доля отличий {diff_ratio:.2%} превышает порог {THRESHOLD:.0%}"
