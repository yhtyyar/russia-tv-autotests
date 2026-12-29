# Changelog

Все значимые изменения в проекте документируются в этом файле.

Формат основан на [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/),  
а версионирование следует [Semantic Versioning](https://semver.org/lang/ru/).

## [Unreleased]

### Added

- E2E-тесты избранных каналов и выбора региона, переход на канал из результатов поиска,
  доступность страницы канала; component-тесты на те же методы Page Object
- Детектор anti-bot (`utils/antibot.py`): JS-challenge servicepipe, интерактивная капча, страница 403;
  `BasePage.goto` и smoke/e2e/integration пропускают тест с причиной `blocked by anti-bot: …`,
  в конце прогона — счётчик таких пропусков, в Allure — категория «Anti-bot block»
- Контракты robots.txt и sitemap (pydantic), component-тесты Page Object на HTML-фикстурах (#9)
- `environment.properties` для Allure пишется из фактического запуска (`utils/allure_env.py`)
- Опция `--video` (по умолчанию `retain-on-failure`); `pytest-xdist` в Makefile (`XDIST`)
- Неблокирующий `smoke` job в CI; раздел README «Как запускать e2e: доступ без капчи»
- CI/CD workflow только для ручного запуска (`workflow_dispatch`) с выбором suite и browser
- JUnit XML артефакты в CI
- CODEOWNERS, Dependabot, Issue/PR templates
- Цель `make pre-commit` в Makefile
- Раздел «Логирование» в README
- Badges (shields) в README
- Оглавление (TOC) в README

### Changed

- Тесты адаптированы под редизайн сайта (декабрь 2026): категории ищутся по `data-test` без тега, карточки разбираются
  по `data-test`, а не по номеру строки («Осталось N мин» попадало в название передачи)
- Поиск проверяется по выпадающему списку с тремя исходами (`expected` в `search_queries.json`). Прежние проверки
  смотрели на карточки и отсутствие «ничего не найдено» и после редизайна проходили бы без результатов
- Тесты доступности падают, если axe не установлен (раньше `xfail` скрывал отсутствие файла), и на любом критичном
  или серьёзном нарушении не из списка известных; картинка-приманка рекламного скрипта исключена
- Отсутствие поля поиска и кнопки «Загрузить еще» — падение теста, а не пропуск; запасной селектор `h1` убран
- Визуальные тесты без эталона пропускаются с причиной вместо постоянного падения
- `browser` и `playwright_instance` — session scope, `context`/`page` — на тест (loop scope сессии);
  видео остаётся только у упавших тестов и прикладывается после закрытия страницы
- Метаданные Allure (feature/story/severity) строятся только в `conftest.py`, дублирующие декораторы убраны
- `query_selector*` → `locator` в Page Object, `wait_for_selector` → `expect`;
  `BasePage.wait_for_load` по умолчанию `domcontentloaded`
- Проверки футера (`href`), meta description и страницы канала (передачи EPG) стали строгими;
  URL в тестах берутся из `get_settings().base_url`
- CI: убран Яндекс Браузер на Linux, лишняя матрица в `cross-browser.yml`, smoke добавлен
- README переписан в профессиональном стиле с таблицами и чёткой структурой
- `.pre-commit-config.yaml`: удалена несуществующая папка `api/`

### Fixed

- Dockerfile и README: `npm ci` заменён на `npm install`, потому что `package-lock.json` в репозитории нет
- Зарегистрирован pytest-маркер `chaos`; `pytest_collection_modifyitems` больше
  не вызывает `allure.dynamic.*` на этапе collection (перенесено в autouse-фикстуру)
  — `uv run pytest` больше не падает с `INTERNALERROR`
- `HomePage.get_categories()` теперь парсит реальный DOM (жанровые категории,
  `li[data-test='category-button']`) вместо возврата захардкоженной заглушки
- `SchedulePage.select_date()` переписан для нативного `input[type="date"]`
  с явным `NotImplementedError`, если date picker отсутствует на странице
- `ChannelPage` переведён на реальную схему URL сайта — `/{slug}?region={id}`
  вместо несуществующей `/channel/{id}`
- Исправлен системный баг с CSS-селекторами через запятую в
  `pages/category_page.py`, `pages/channel_page.py`
- Исправлен баг в `core/self_healing.py`: `RoleFallback` подставлял `role=link`
  почти для любого селектора (проверка на подстроку `"a" in selector`)
- Заменены слабые/тавтологические утверждения (`assert X is not None` для
  методов, никогда не возвращающих `None`; сравнение URL) на осмысленные
  проверки реального состояния DOM — `test_channel_filtering.py`,
  `test_chaos_resilience.py`, `test_error_pages.py`, `test_state_navigation.py`,
  `test_empty_states.py`, `test_search_edge_cases.py`
- Все `page.wait_for_timeout(N)` заменены на `expect(...).to_be_visible()` /
  `wait_for_selector` / `wait_for_url`, кроме документированного случая в
  `test_mobile_home.py` (networkidle не наступает из-за фоновых метрик/рекламы)
- Устранена тройная дублирование dark-mode/cookie/footer/meta-tags методов
  между `HomePage`, `ChannelPage`, `SchedulePage` — общая логика перенесена
  в `core/base_page.py`
- Все `wait_for_timeout` в тестах e2e заменены на explicit waits
- Удалён мёртвый код API (`api_base_url`, `api_timeout`, `test_data_loader.py`)
- Bare `pass` в тестах заменён на `pytest.skip`
- Исправлено поле автора во всех git-коммитах на `Yhtyyar <kadyrow1506@gmail.com>`

### Removed

- `core/self_healing.py` (`SelfHealingLocator`): тихое «лечение» давало зелёные тесты на чужом элементе
- `tests/e2e/test_date_picker.py`, `SchedulePage.select_date/get_available_dates/get_programs`,
  `pages/category_page.py`, `pages/components/navigation.py`, `config/environments.py`
- `test_category_filter_clickable` (`is_enabled()` на `<li>` всегда истина)
- Неиспользуемые настройки: `parallel_workers`, `environment`, `GITHUB_TOKEN`, `API_*` в `.env.example`
- `tests/e2e/test_dark_mode.py` и все связанные методы/селекторы — на живом
  сайте нет переключателя тёмной темы (проверено вручную)
- Неиспользуемые `ChannelFactory`, `CategoryFactory`, `ScheduleItemFactory` из
  `test_data/factories.py` (осталась только `SearchQueryFactory`)
- `test_data/channels.json` — не использовался ни одним тестом
- Зависимость `faker` из dev-extras (была нужна только удалённой `ScheduleItemFactory`)

## [1.0.0] — 2026-06-29

### Added

- Профессиональный фреймворк автоматизации тестирования для russia-tv.online
- 80+ тестов: smoke, unit, integration, e2e
- Page Object Model с TypedDict типизацией
- Playwright async API для браузерной автоматизации
- Allure + pytest-html отчётность
- Локальный axe-core для accessibility-тестов
- Мягкие проверки через pytest-check
- Логирование во всех Page Objects
- GitHub Actions CI с матричным тестированием (Chromium + Firefox)
- Visual regression через Pillow
- Playwright tracing для отладки упавших тестов
