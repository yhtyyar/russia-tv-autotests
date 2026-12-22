"""Pytest fixtures and configuration."""

import logging
import os
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

import allure
from config.settings import Settings, get_settings
from core.browser_manager import BrowserManager
from core.logger import setup_logging
from utils.allure_env import write_environment
from utils.antibot import SKIP_PREFIX

setup_logging()

logger = logging.getLogger("russia_tv_tests.conftest")

FAILED_KEY = pytest.StashKey[bool]()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register custom CLI options."""
    parser.addoption(
        "--update-baselines",
        action="store_true",
        default=False,
        help="Update visual regression baseline screenshots",
    )
    parser.addoption(
        "--tracing",
        action="store_true",
        default=False,
        help="Record Playwright traces for failed E2E tests",
    )
    parser.addoption(
        "--video",
        action="store",
        default="retain-on-failure",
        choices=["off", "retain-on-failure"],
        help="Видео тестов: retain-on-failure (по умолчанию, остаётся только у упавших) или off",
    )
    parser.addoption(
        "--remote-provider",
        action="store",
        default=None,
        choices=["browserstack", "sauce"],
        help="Run tests on cloud provider (browserstack or sauce)",
    )


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> None:
    """Track test outcome for artifact collection in fixture teardown."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        item.stash[FAILED_KEY] = report.failed


def pytest_sessionfinish(session: pytest.Session) -> None:
    """Записать environment.properties в Allure results (один раз, из xdist-контроллера)."""
    results_dir = session.config.option.allure_report_dir
    if results_dir and not hasattr(session.config, "workerinput"):
        write_environment(Path(results_dir), get_settings())


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    """Показать, сколько тестов пропущено из-за anti-bot, а не из-за самих проверок."""
    skipped = terminalreporter.stats.get("skipped", [])
    blocked = sum(1 for report in skipped if SKIP_PREFIX in str(report.longrepr))
    if blocked:
        terminalreporter.write_sep(
            "-", f"anti-bot: {blocked} of {len(skipped)} skips - site returned challenge/captcha"
        )


@pytest.fixture(scope="session")
def settings() -> Settings:
    """Provide project settings."""
    return get_settings()


# Браузер живёт всю сессию (в каждом xdist-воркере свой), контекст и страница — на тест.
# Для этого и тесты, и фикстуры работают в одном event loop (loop_scope="session").
SESSION_LOOP = {"scope": "session", "loop_scope": "session"}

MOBILE_USER_AGENT = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
    "Mobile/15E148 Safari/604.1"
)


@pytest_asyncio.fixture(**SESSION_LOOP)
async def playwright_instance() -> AsyncGenerator[Playwright, None]:
    """Provide Playwright instance for the whole session."""
    async with async_playwright() as pw:
        yield pw


@pytest_asyncio.fixture(**SESSION_LOOP)
async def browser(
    playwright_instance: Playwright, request: pytest.FixtureRequest
) -> AsyncGenerator[Browser, None]:
    """Provide launched browser for the test session.

    Поддерживает chromium, firefox, webkit и yandex (через chromium
    с кастомным executable_path). Также поддерживает remote cloud providers
    через --remote-provider.
    """
    from config.browsers import detect_yandex_browser, launch_browser
    from config.remote import get_browserstack_url, get_sauce_url

    remote = request.config.getoption("--remote-provider")
    if remote == "browserstack":
        ws_url = get_browserstack_url()
        if ws_url:
            b = await playwright_instance.chromium.connect(ws_url)
            yield b
            await b.close()
            return
    elif remote == "sauce":
        # Sauce Labs через CDP WebSocket
        sauce_url = get_sauce_url()
        if sauce_url:
            b = await playwright_instance.chromium.connect_over_cdp(sauce_url)
            yield b
            await b.close()
            return

    s = get_settings()
    if s.browser == "yandex":
        yandex_path = detect_yandex_browser()
        browser_type = playwright_instance.chromium
        b = await launch_browser(
            browser_type=browser_type,
            headless=s.headless,
            slow_mo=s.slow_mo,
            executable_path=yandex_path,
        )
    else:
        browser_type = getattr(playwright_instance, s.browser, playwright_instance.chromium)
        b = await launch_browser(
            browser_type=browser_type,
            headless=s.headless,
            slow_mo=s.slow_mo,
        )
    yield b
    await b.close()


async def _context_with_artifacts(
    browser: Browser, request: pytest.FixtureRequest, **options: Any
) -> AsyncGenerator[BrowserContext, None]:
    """Контекст на тест: видео пишется всегда, но сохраняется только упавшим тестам;
    trace (по ``--tracing``) — тоже только упавшим.
    """
    video_enabled = request.config.getoption("--video") != "off"
    tracing_enabled = request.config.getoption("--tracing")
    ctx = await browser.new_context(
        record_video_dir="reports/videos" if video_enabled else None, **options
    )
    if tracing_enabled:
        await ctx.tracing.start(screenshots=True, snapshots=True, sources=True)
    yield ctx
    if tracing_enabled and request.node.stash.get(FAILED_KEY, False):
        trace_path = f"reports/traces/{request.node.name}.zip"
        os.makedirs("reports/traces", exist_ok=True)
        await ctx.tracing.stop(path=trace_path)
        allure.attach.file(trace_path, name="trace", attachment_type=allure.attachment_type.ZIP)
    await ctx.close()


async def _page_with_artifacts(
    context: BrowserContext, request: pytest.FixtureRequest
) -> AsyncGenerator[Page, None]:
    """Страница на тест: при падении — скриншот и видео в Allure, у прошедших видео удаляется."""
    p = await context.new_page()
    yield p
    failed = request.node.stash.get(FAILED_KEY, False)
    if failed:
        os.makedirs("reports/screenshots", exist_ok=True)
        screenshot_path = f"reports/screenshots/{request.node.name}.png"
        try:
            await p.screenshot(path=screenshot_path, full_page=True)
            allure.attach.file(
                screenshot_path,
                name="screenshot_on_failure",
                attachment_type=allure.attachment_type.PNG,
            )
        except Exception as exc:
            logger.warning("Screenshot failed: %s", exc)
    await p.close()  # файл видео финализируется только после закрытия страницы
    if p.video:
        try:
            if failed:
                allure.attach.file(
                    await p.video.path(),
                    name="video_recording",
                    attachment_type=allure.attachment_type.WEBM,
                )
            else:
                await p.video.delete()
        except Exception as exc:
            logger.warning("Video handling failed: %s", exc)


@pytest_asyncio.fixture
async def context(
    browser: Browser, request: pytest.FixtureRequest
) -> AsyncGenerator[BrowserContext, None]:
    """Provide fresh desktop browser context (artifacts only on failure)."""
    async for ctx in _context_with_artifacts(
        browser, request, viewport={"width": 1920, "height": 1080}
    ):
        yield ctx


@pytest_asyncio.fixture
async def mobile_context(
    browser: Browser, request: pytest.FixtureRequest
) -> AsyncGenerator[BrowserContext, None]:
    """Provide fresh mobile browser context (artifacts only on failure)."""
    async for ctx in _context_with_artifacts(
        browser,
        request,
        viewport={"width": 390, "height": 844},
        user_agent=MOBILE_USER_AGENT,
        is_mobile=True,
        has_touch=True,
        device_scale_factor=3,
    ):
        yield ctx


@pytest_asyncio.fixture
async def page(
    context: BrowserContext, request: pytest.FixtureRequest
) -> AsyncGenerator[Page, None]:
    """Provide fresh desktop page."""
    async for p in _page_with_artifacts(context, request):
        yield p


@pytest_asyncio.fixture
async def mobile_page(
    mobile_context: BrowserContext, request: pytest.FixtureRequest
) -> AsyncGenerator[Page, None]:
    """Provide fresh mobile page."""
    async for p in _page_with_artifacts(mobile_context, request):
        yield p


@pytest_asyncio.fixture
async def browser_manager(
    playwright_instance: Playwright,
) -> AsyncGenerator[BrowserManager, None]:
    """Provide BrowserManager for direct control."""
    manager = BrowserManager(playwright_instance)
    try:
        yield manager
    finally:
        await manager.close()


SEVERITY_MAP = {
    "smoke": "CRITICAL",
    "accessibility": "MINOR",
    "error_handling": "NORMAL",
    "state_transition": "NORMAL",
    "performance": "NORMAL",
    "visual": "MINOR",
    "responsive": "NORMAL",
    "cookie": "NORMAL",
    "seo": "NORMAL",
    "footer": "NORMAL",
    "load_more": "NORMAL",
    "empty_state": "NORMAL",
    "keyboard": "NORMAL",
    "channel": "NORMAL",
    "yandex": "NORMAL",
}

FEATURE_MAP = {
    "test_home_page": "Главная страница",
    "test_search_edge_cases": "Поиск",
    "test_state_navigation": "Навигация",
    "test_footer_links": "Футер",
    "test_cookie_consent": "Cookie-баннер",
    "test_accessibility": "Доступность",
    "test_error_pages": "Обработка ошибок",
    "test_responsive": "Адаптивный дизайн",
    "test_seo_meta": "SEO",
    "test_schedule_navigation": "Расписание",
    "test_channel_detail": "Страница канала",
    "test_channel_filtering": "Фильтрация каналов",
    "test_load_more": "Пагинация",
    "test_empty_states": "Пустые состояния",
    "test_keyboard_navigation": "Клавиатурная навигация",
    "test_visual_regression": "Визуальная регрессия",
    "test_mobile_home": "Мобильная версия",
    "test_mobile_navigation": "Мобильная навигация",
    "test_performance_vitals": "Производительность",
    "test_chaos_resilience": "Устойчивость к сбоям",
    "test_critical_paths": "Smoke: критические пути",
}


def _resolve_allure_metadata(item: pytest.Item) -> tuple[str, str, str, str]:
    """Derive Allure feature/story/title/severity from a test item.

    Args:
        item: Collected pytest test item.

    Returns:
        Кортеж (feature, story, title, severity_name).
    """
    module_name = item.module.__name__.split(".")[-1]
    feature = FEATURE_MAP.get(module_name, "E2E Тесты")

    doc = item.obj.__doc__
    story = (doc or item.name.replace("test_", "").replace("_", " ")).strip().split("\n")[0][:80]
    title = doc.strip().split("\n")[0][:120] if doc else story

    severity = "NORMAL"
    for marker in item.iter_markers():
        if marker.name in SEVERITY_MAP:
            severity = SEVERITY_MAP[marker.name]
            break

    return feature, story, title, severity


@pytest.fixture(autouse=True)
def _apply_allure_metadata(request: pytest.FixtureRequest) -> None:
    """Apply dynamic Allure feature/story/title/severity for the running test.

    Must run during test execution (not collection) — allure.dynamic.* writes
    into the currently-executing test's context, which does not exist yet at
    collection time.
    """
    item = request.node
    if not item.nodeid.startswith(("tests/e2e/", "tests/smoke/")):
        return

    feature, story, title, severity = _resolve_allure_metadata(item)
    allure.dynamic.feature(feature)
    allure.dynamic.story(story)
    allure.dynamic.title(title)
    sev = getattr(allure.severity_level, severity, allure.severity_level.NORMAL)
    allure.dynamic.severity(sev)


@pytest.fixture(autouse=True)
def _env_setup() -> None:
    """Ensure required directories exist before each test."""
    os.makedirs("reports/allure-results", exist_ok=True)
    os.makedirs("reports/screenshots", exist_ok=True)
    os.makedirs("reports/html-report", exist_ok=True)
    os.makedirs("reports/videos", exist_ok=True)
    os.makedirs("reports/traces", exist_ok=True)
