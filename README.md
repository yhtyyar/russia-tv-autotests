# russia-tv-tests

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![pytest](https://img.shields.io/badge/pytest-8.x-yellow?logo=pytest)](https://pytest.org/)
[![Playwright](https://img.shields.io/badge/Playwright-async-green?logo=microsoftedge)](https://playwright.dev/python/)
[![Ruff](https://img.shields.io/badge/Ruff-linter%20%26%20formatter-261230?logo=ruff)](https://docs.astral.sh/ruff/)
[![MyPy](https://img.shields.io/badge/MyPy-strict-2A6DB8?logo=python)](https://mypy-lang.org/)
[![Bandit](https://img.shields.io/badge/Bandit-SAST-red?logo=bandit)](https://bandit.readthedocs.io/)
[![Allure](https://img.shields.io/badge/Allure-Report-orange?logo=allure)](https://docs.qameta.io/allure/)

</div>

---

> **In English.** Test automation framework for [russia-tv.online](https://russia-tv.online/), a Nuxt.js
> SPA with TV listings. Python 3.12, pytest, Playwright (async) and httpx; layered as unit, component,
> contract, integration and e2e suites with a Page Object Model. The site sits behind an anti-bot
> service, which is **not** circumvented: a test that meets a challenge, captcha or 403 is skipped with
> the reason `blocked by anti-bot: …` instead of failing or passing against a placeholder page, and
> those skips are counted in the pytest summary and in an Allure category. CI runs lint, unit,
> component and integration on every push; e2e and mobile are manual, because GitHub runners are
> blocked by the site. [Allure report](https://yhtyyar.github.io/russia-tv-autotests/allure/) ·
> the rest of this README is in Russian.

Фреймворк автоматизированного тестирования для [russia-tv.online](https://russia-tv.online/) — телепрограммы на Nuxt.js SPA.

**[Allure-отчётность](https://yhtyyar.github.io/russia-tv-autotests/allure/)** — тренды, скриншоты, история прогонов.  
В CI идут lint, unit, component, integration и (неблокирующий) smoke; e2e и mobile запускаются вручную (`workflow_dispatch`), потому что сайт блокирует серверы GitHub.

<p align="center">
  <a href="https://yhtyyar.github.io/russia-tv-autotests/allure/">
    <img src="docs/images/allure-report.png" alt="Allure Report — пример живого отчёта" width="800">
  </a>
</p>

---

## Возможности

- ✅ **Наборы** smoke, unit, component, integration, e2e, mobile (актуальное число тестов — `uv run pytest --collect-only -q`)
- ✅ **Page Object Model** с прямыми локаторами и ожиданиями `expect`; «самолечения» селекторов нет — оно давало зелёные тесты на чужом элементе
- ✅ **Компонентные тесты POM** — page objects на сохранённой HTML-разметке через `page.route`, без живого сайта; идут в CI
- ✅ **Контрактные проверки** — robots.txt и sitemap index разбираются в pydantic-модели и проверяются по схеме
- ✅ **Честные пропуски** — если сайт отдал challenge, капчу или страницу 403 (anti-bot), тест пропускается с причиной
  `blocked by anti-bot: …`, а не падает и не «проходит» на заглушке; число таких пропусков — в итоговой сводке pytest и в категории Allure
- ✅ **Chaos-инжиниринг** — блокировка API/CDN, CPU throttling, офлайн-режим
- ✅ **Cross-browser** — Chromium, Firefox, WebKit, Яндекс Браузер, BrowserStack/Sauce Labs
- ✅ **Mobile** — реальная эмуляция устройства (iPhone 14 Pro), а не просто resize вьюпорта
- **Сравнение скриншотов** — локальный инструмент «до и после»; эталона в репозитории нет, потому что главная
  меняется в течение дня, и без снятого эталона эти тесты пропускаются
- ✅ **Accessibility** — axe-core (WCAG 2.1 AA) + клавиатурная навигация
- ✅ **Performance budgets** — Core Web Vitals (LCP/CLS/FCP/TTFB) с историей
- ✅ **Allure + Performance Dashboard** — публикуются на GitHub Pages автоматически
- ✅ **Docker** — воспроизводимый прогон в контейнере

---

## Содержание

- [Возможности](#возможности)
- [Технологический стек](#технологический-стек)
- [Архитектура](#архитектура)
- [Ключевые архитектурные решения](#ключевые-архитектурные-решения)
- [Анализ тестового набора](#анализ-тестового-набора)
- [Применённые техники дизайна тестов](#применённые-техники-дизайна-тестов)
- [Маркеры](#маркеры)
- [Установка](#установка)
- [Запуск тестов](#запуск-тестов)
- [Логирование](#логирование)
- [Отчётность](#отчётность)
- [CI/CD](#cicd)
- [Автор](#автор)

---

## Технологический стек

| Категория                                  | Технология                                                                  |
| --------------------------------------------------- | ------------------------------------------------------------------------------------- |
| **Язык**                                        | Python 3.12                                                                           |
| **Тестовый раннер**                   | pytest + pytest-asyncio                                                               |
| **Браузерная автоматизация** | Playwright (async API)                                                                |
| **HTTP-клиент**                               | httpx                                                                                 |
| **Конфигурация**                        | Pydantic Settings                                                                     |
| **Отчётность**                            | Allure + pytest-html                                                                  |
| **Линтинг**                                  | Ruff, MyPy (strict), Bandit                                                           |
| **Мягкие проверки**                   | pytest-check                                                                          |
| **Доступность**                          | axe-core (локальный, npm)                                                    |
| **Mobile**                                          | Playwright device emulation (iPhone 14 Pro)                                           |
| **Региональный браузер**         | Яндекс Браузер (Chromium-based, автоопределение пути) |
| **CI/CD**                                           | GitHub Actions (lint/unit/component/integration/smoke на push/PR, e2e вручную) |

---

## Архитектура

```
russia-tv-tests/
├── config/          # Конфиги окружения, аргументы запуска браузера, Pydantic settings
├── core/            # BasePage (goto с anti-bot-гардом), Logger, кастомные исключения
├── pages/           # Page Objects (Home, Schedule, Channel)
├── tests/
│   ├── smoke/       # Быстрая проверка критических путей (< 2 мин)
│   ├── unit/        # Изолированные тесты (дата-хелперы, разборщики robots/sitemap, детектор anti-bot)
│   ├── component/   # Page Objects на HTML-фикстурах (браузер, но без сайта)
│   ├── integration/ # HTTP: доступность, performance budget, контракты robots.txt/sitemap
│   └── e2e/         # Браузерные тесты: UX, SEO, a11y, клавиатура, mobile
├── utils/           # Скриншоты, даты, сравнение изображений, разбор sitemap, детектор anti-bot, environment.properties
├── test_data/       # JSON тестовые данные
└── reports/         # Allure-результаты, скриншоты, HTML-отчёты, JUnit XML
```

---

## Ключевые архитектурные решения

1. **Async-first** — `async/await` для Playwright
2. **Type Safety** — TypedDict + MyPy strict
3. **Обработка ошибок** — кастомные исключения с логированием
4. **SOLID** — одна ответственность на класс
5. **Безопасность** — Bandit SAST в CI
6. **Наблюдаемость** — Allure + скриншоты + логи
7. **Фикстуры** — браузер на сессию (в каждом xdist-воркере свой), контекст и страница на тест; видео пишется
   всегда, но остаётся только у упавших тестов (`--video off` отключает), trace — `--tracing`, только у упавших
8. **Стабильность** — ожидания через `expect` вместо фиксированных пауз; пауза осталась только там, где
   проверяется, что событие *не* произошло (`HomePage.wait_search_debounce`)
9. **Тесты не зависят от блокировки там, где это возможно** — логика POM проверяется на фикстурах;
   браузерные, smoke и HTTP-тесты распознают заглушку anti-bot (`utils/antibot.py`) и пропускаются с причиной.
   Защита сайта не обходится

---

## Анализ тестового набора


| Набор           | Где идёт           | Назначение                                                  | Техника                                                               |
| --------------- | ------------------ | ----------------------------------------------------------- | --------------------------------------------------------------------- |
| **Smoke**       | вручную            | Критические пути                                            | —                                                                     |
| **Unit**        | CI (push/PR)       | Утилиты, разборщики robots/sitemap, детектор anti-bot       | Эквивалентное разбиение                                               |
| **Component**   | CI (push/PR)       | Page Objects на HTML-фикстурах                              | —                                                                     |
| **Integration** | CI (push/PR)       | Доступность, performance budget, контракты robots/sitemap   | Граничные значения                                                    |
| **E2E**         | вручную            | Браузерная автоматизация, chaos-инжиниринг                  | Эквивалентное разбиение, диаграмма состояний, предугадывание ошибок   |
| **Mobile**      | вручную            | Мобильный viewport, touch, SPA навигация                    | Попарное тестирование                                                 |

Число тестов не фиксируется в README: `uv run pytest --collect-only -q` (по набору — добавить каталог).

Из CI сайт почти всегда отдаёт JS-challenge или капчу, поэтому тесты, которым нужна страница сайта, там пропускаются
(причина видна в Allure, категория «Anti-bot block», и в сводке pytest); robots.txt и sitemap.xml защита не закрывает —
их контракты проверяются в каждом прогоне.

> **Статус e2e / smoke / mobile.** Эти наборы рассчитаны на живой DOM сайта. С IP, на котором сайт показывает капчу,
> они не выполняются, а честно пропускаются. Последний полный прогон без капчи — 2026-12-29, локально, Chrome:
> smoke, integration и e2e вместе с mobile и chaos — 101 passed, 2 skipped (сравнение скриншотов без эталона),
> 1 xfailed (дефект сайта с регионом). Firefox, WebKit и Яндекс Браузер в этом прогоне не проверялись.

---

## Применённые техники дизайна тестов

1. **Эквивалентное разбиение** — поисковый ввод с тремя исходами: есть результаты, «ничего не найдено», пустой запрос
2. **Анализ граничных значений** — performance budget (2.0 s / 2.5 s)
3. **Диаграмма состояний** — навигация Главная ↔ Расписание ↔ Канал
4. **Предугадывание ошибок** — 404, офлайн, медленная сеть 3G
5. **Попарное тестирование** — вьюпорты (375×667, 768×1024, 1920×1080)

---

## Маркеры


| Маркер                    | Назначение                             |
| ------------------------------- | ------------------------------------------------ |
| `@pytest.mark.smoke`            | Sanity-проверка                          |
| `@pytest.mark.unit`             | Изолированные тесты            |
| `@pytest.mark.component`        | POM на HTML-фикстурах, без сайта |
| `@pytest.mark.integration`      | Интеграция                             |
| `@pytest.mark.e2e`              | Браузерная автоматизация  |
| `@pytest.mark.visual`           | Сравнение скриншотов          |
| `@pytest.mark.responsive`       | Адаптивные вьюпорты            |
| `@pytest.mark.error_handling`   | 404, офлайн, невалидный ввод |
| `@pytest.mark.state_transition` | Навигационные потоки          |
| `@pytest.mark.performance`      | Performance budget                               |
| `@pytest.mark.accessibility`    | WCAG / клавиатура                      |
| `@pytest.mark.flaky`            | Нестабильные (retry)                 |
| `@pytest.mark.slow`             | > 30 секунд                                |
| `@pytest.mark.chaos`            | Chaos-инжиниринг (сбои сети/API)  |
| `@pytest.mark.cookie`           | Cookie-баннер                              |
| `@pytest.mark.seo`              | Meta-теги                                    |
| `@pytest.mark.footer`           | Футер                                       |
| `@pytest.mark.load_more`        | Пагинация                               |
| `@pytest.mark.empty_state`      | Пустые состояния                  |
| `@pytest.mark.mobile`           | Мобильный viewport (390×844)           |
| `@pytest.mark.yandex`           | Яндекс Браузер                      |

---

## Установка

```bash
git clone https://github.com/yhtyyar/russia-tv-autotests.git
cd russia-tv-autotests
make install
# Или вручную: uv sync --extra dev && uv run playwright install && npm install
cp .env.example .env
```

---

## Запуск тестов

```bash
# Основные наборы
make smoke          # Sanity (< 2 мин)
make unit           # Изолированные тесты
make component      # POM на HTML-фикстурах (нужен только Chromium)
make integration    # Доступность + performance
make e2e            # Браузерная автоматизация
make mobile         # iPhone 14 Pro viewport
make yandex         # Яндекс Браузер
make regression     # Всё, кроме визуала
make regression-flaky # С retry flaky

# Специализированные
make visual-update  # Снять эталон «до» (локально)
make visual         # Сравнить с эталоном
make error          # Граничные случаи
make state          # Навигационные потоки
make perf           # Performance budget
make a11y           # Accessibility
make cookie         # Cookie-баннер
make seo            # Meta-теги
make footer         # Футер
make load-more      # Пагинация
make empty          # Пустые состояния
make keyboard       # Клавиатура
make channel        # Страница канала

# Утилиты
make e2e-trace      # С Playwright tracing
make coverage       # Покрытие кода
make allure-html    # Сгенерировать Allure HTML
make allure         # Открыть Allure в браузере
make test           # unit + integration (быстро)
```

### Прямые команды pytest

```bash
uv run pytest tests/smoke/ -v
uv run pytest -m "not slow" -v
uv run pytest -m "smoke or unit" -v
uv run pytest tests/e2e/ -v -m mobile
BROWSER=yandex uv run pytest tests/e2e/ -v -m "not mobile"
uv run pytest tests/e2e/test_visual_regression.py -v --update-baselines
uv run pytest -m chaos -v  # Chaos-инжиниринг (сбои сети/API)
```

> Известные ограничения фичей сайта (dark mode, date picker и т.д.) описаны
> в [CLAUDE.md](CLAUDE.md#известные-ограничения).

### Как запускать e2e: доступ без капчи

Сайт стоит за anti-bot защитой (servicepipe): для части IP — JS-challenge, интерактивная капча или страница 403.
Тесты её **не обходят**. Что делать:

- попросить владельца сайта добавить IP машины/раннера в whitelist либо выдать тестовый стенд без защиты
  (адрес — в `BASE_URL` файла `.env`);
- без такого доступа `smoke`, `e2e` и `mobile` завершатся пропусками `blocked by anti-bot: …`, а в конце прогона
  pytest напечатает `anti-bot: N of M skips`. Это не «зелёный» результат, а «не проверено»;
- `unit`, `component` и контракты robots/sitemap от блокировки не зависят.

### Параллельный запуск

`pytest-xdist` включён в Makefile для `component`, `e2e`, `mobile`, `regression` (`-n auto --dist loadfile`);
отключить — `make e2e XDIST=`. Прямая команда: `uv run pytest tests/e2e/ -n auto --dist loadfile`.
Замеры производительности (`test_performance_vitals`, `integration/test_performance_budget`) чувствительны к нагрузке —
гонять их отдельно, без `-n`.

---

## Логирование

```bash
LOG_LEVEL=DEBUG uv run pytest tests/e2e/ -v
```


| Место         | Уровень | Пример                                 |
| ------------------ | -------------- | -------------------------------------------- |
| `BasePage.goto()`  | INFO           | `Navigating to https://russia-tv.online/...` |
| `BasePage.click()` | DEBUG          | `Clicking selector: footer a`                |
| `BasePage.fill()`  | DEBUG          | `Filling selector input[type='search']`      |

---

## Отчётность

### Локальные отчёты


| Путь                  | Содержимое                |
| ------------------------- | ----------------------------------- |
| `reports/allure-results/` | Сырые результаты     |
| `reports/allure-report/`  | HTML (после`make allure-html`) |
| `reports/screenshots/`    | Скриншоты упавших тестов     |
| `reports/videos/`         | Видео упавших тестов           |
| `reports/traces/`         | Playwright-трейсы             |

```bash
make allure-html    # Сгенерировать
make allure         # Открыть в браузере
make e2e-trace      # С Playwright tracing
make coverage       # htmlcov/index.html
```

### Allure на GitHub Pages

**`https://yhtyyar.github.io/russia-tv-autotests/allure/`**

Отчёт с трендами, скриншотами и историей прогонов. Генерируется в CI (в git не хранится); каждый прогон CI
также прикладывает его артефактом `allure-report`. Источник Pages в репозитории — **GitHub Actions**
(Settings → Pages → Source), ветки `gh-pages` нет: публикует job `deploy-pages` (`actions/deploy-pages`) в `ci.yml`
и workflow `allure-pages.yml`. В `ci.yml` публикация включается переменной репозитория `PAGES_DEPLOY=true`
и идёт только из `master`; вместе с отчётом публикуется Performance Dashboard (`/perf/`: Core Web Vitals, история метрик).

---

## CI/CD

Запуск: при push и PR в `master` — lint, unit, component, integration, smoke;
вручную — **Actions → Test Automation CI → Run workflow** (`workflow_dispatch`), там же e2e и mobile.
Integration/E2E/mobile ходят на живой сайт и перезапускают упавшие тесты (`--reruns 2`). Браузерные E2E/mobile
не гоняются автоматически: anti-bot сайта блокирует IP GitHub-раннеров. Smoke идёт на push/PR, но не блокирует их
(`continue-on-error`): с раннера он обычно пропускается с причиной `blocked by anti-bot`, в логе — число пропусков.
Расписания (cron) нет: сайт в CI не мониторится. Яндекс Браузер в CI не поддерживается — только локально (`make yandex`).


| Suite         | Что запускается                                                                |
| ------------- | -------------------------------------------------------------------------------------------- |
| `lint`        | Ruff + MyPy + Bandit                                                                         |
| `unit`        | Быстрый фидбек                                                                  |
| `smoke`       | Критические пути (неблокирующий; без доступа к сайту — пропуски)                |
| `component`   | Page Objects на HTML-фикстурах (Chromium, без сайта)                            |
| `integration` | Доступность, performance budget, контракты robots.txt/sitemap                |
| `e2e`         | Браузерная автоматизация (Chromium / Firefox / WebKit)           |
| `mobile`      | Мобильные тесты                                                                |
| `all`         | Всё последовательно                                                        |

**Артефакты**: `screenshots-*.zip`, `allure-results-*.zip`, `junit-*.xml`

---

## Автор

**Yhtyyar** — QA Automation Engineer
Email: [kadyrow1506@gmail.com](mailto:kadyrow1506@gmail.com)

---

<div align="center">

*Проект создан в учебных целях для демонстрации компетенций в автоматизации тестирования.*

</div>
