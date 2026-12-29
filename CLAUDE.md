# Project Memory: russia-tv-tests

## Overview

Production-ready test automation framework for [russia-tv.online](https://russia-tv.online/).

## Architecture

- **Framework**: Python 3.12 + pytest + Playwright (async) + httpx
- **Pattern**: Page Object Model (общая логика — в `core/base_page.py`)
- **Structure**:
  - `config/` — Settings, browser configs, remote providers
  - `core/` — BasePage (goto с anti-bot-гардом), exceptions
  - `pages/` — Page Objects (HomePage, SchedulePage, ChannelPage)
  - `tests/` — unit / component / integration / smoke / e2e
  - `utils/` — antibot, sitemap, allure_env, date_helpers, screenshot_utils, image_diff
  - `test_data/` — фикстуры (`search_queries.json`) и `factories.py` (SearchQueryFactory)

  Отдельного слоя API-клиентов (`api/`, `BaseAPI`) в проекте больше нет —
  он был удалён как мёртвый код, поскольку у сайта нет публичного REST API
  (см. «Site Analysis» ниже). Интеграционные тесты обращаются к сайту напрямую
  через `httpx.AsyncClient`.

## Key Design Decisions

1. **Async first**: All browser and API interactions use `async/await` for performance
2. **Pydantic settings**: Environment-based config via `.env` file
3. **Markers**: `unit`, `integration`, `e2e`, `smoke`, `slow`, `cross_browser`, `responsive`, `chaos`
4. **Allure**: Results written to `reports/allure-results/`
5. **CI/CD**: GitHub Actions: lint, unit, component, integration, smoke на push/PR; e2e/mobile — вручную
   (сайт блокирует раннеры). Расписания нет.
6. **Anti-bot**: сайт за servicepipe (challenge, капча, 403). Защиту **не обходим**: `BasePage.goto` и
   `skip_if_antibot(page)` пропускают тест с причиной `blocked by anti-bot: …`. Для e2e нужен whitelist IP или стенд.
7. **Фикстуры**: browser — session, context/page — на тест; видео только у упавших; метаданные Allure — в `conftest.py`.

## Site Analysis (russia-tv.online)

- **Stack**: Nuxt.js SPA, Tailwind CSS, SSR
- **No public REST API**: Site uses SSR; integration tests hit the site directly via httpx
- **Реальная схема URL канала**: `/{slug}?region={region_id}` (например,
  `/1kanal?region=21`), НЕ `/channel/{id}`
- **Селекторы, сверенные с живым сайтом 2026-12-28 (после редизайна)**:
  - Карточки каналов: `a[href*='region=']`; внутри `[data-test='channel-name']`, `[data-test='active-program-title']`
    и `[data-test='progress-bar']` («Осталось N мин»). Поля брать по `data-test`, не по номеру строки;
    у карточек ниже экрана передача пустая, пока до них не прокрутили
  - Поле поиска: `input[placeholder*='название телеканала']`. Результаты — выпадающий список
    `button[data-test='channel-name-button']` (внутри два `channel-name`: канал и передача).
    Карточки на странице поиск **не фильтрует**, поэтому по ним его результат проверять нельзя
  - Избранное: `button[data-test^='favorite-']`; состояние видно по значку (`use[href='#favorite']`),
    `data-test` меняется с `favorite-add` на `favorite-remove` только после перезагрузки
  - Регион: `[data-test='region-search'] input`, подсказки `button[data-test='region-N']`. После выбора сайт сам
    переходит на `/?region=N` — дождаться этого перехода (`HomePage.select_region`)
  - Ссылка на расписание: `a[href='/epg']`
  - Название канала на странице канала: `h1[data-test='current-channel-name']`
  - Программа канала (EPG): `[data-test='epg-program-start']` / `[data-test='epg-program-title']`
  - Кнопки жанровых категорий на главной: `[data-test='category-button']` (раньше `<li>`, теперь `<div>`)
    (Популярное, Все, Эфирные, Фильмы, Детям, Музыка, Развлечения, Познавательные, Спорт, Новости, Местные)
  - Индикатор «ничего не найдено» при поиске: `[data-test='channel-search-empty']`
  - Cookie-баннер: `[data-test='cookie-description']`, кнопка принятия — `button[data-test='cookie-agree-button']`

## Известные ограничения

- **Тёмная тема (dark mode) отсутствует на сайте.** Полная проверка DOM
  (главная, мобильная версия, страница канала) не нашла ни одного элемента
  с `aria-label`/`data-testid`, указывающего на переключатель темы.
  `tests/e2e/test_dark_mode.py` удалён, соответствующие методы убраны из
  Page Objects.
- **Date picker отсутствует** на `/epg` и на странице конкретного канала.
  `tests/e2e/test_date_picker.py` и `SchedulePage.select_date()` удалены.
  На странице **конкретного канала** (`/{slug}?region=...`) есть переключение дня EPG кнопками
  `button[data-test^="epg-DD.MM.YYYY"]` (например, `epg-01.07.2026`) — пока не покрыто тестами.
- **Фильтрация каналов по категориям работает** (жанровые категории —
  реальная фича сайта, см. «Site Analysis» выше) — ранее
  `HomePage.get_categories()` возвращал захардкоженную заглушку вместо
  реального DOM; это исправлено.

## Commands

```bash
# Linters
uv run ruff check .
uv run ruff format .
uv run mypy .
uv run bandit -r core/ pages/ utils/ config/

# Tests
uv run pytest tests/unit/ tests/component/ -v
uv run pytest tests/integration/ -v
uv run pytest tests/e2e/ -v

# Allure report
uv run allure serve reports/allure-results
```
