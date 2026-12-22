# Тест-план: russia-tv.online

## Область покрытия

Тестирование охватывает онлайн-телепрограмму https://russia-tv.online/ **только с точки зрения внешнего пользователя**.
Покрыто (набор тестов — `uv run pytest --collect-only -q`):
- Главная страница с сеткой каналов
- Фильтрация по жанровым категориям (проверена категория «Спорт»)
- Поиск (эквивалентное разбиение, пустое состояние)
- Страница расписания `/epg` и страницы каналов `/{slug}?region=N`
- Адаптивный дизайн и мобильная версия
- Cookie-согласие
- Ссылки в футере, SEO meta-теги
- «Загрузить еще», пустые состояния
- Клавиатурная навигация и доступность (axe-core)
- Обработка ошибок, chaos-сценарии, визуальная регрессия, Core Web Vitals

Не покрыто (кандидаты на следующие итерации, нужен живой DOM): переключение дней EPG на странице канала
(`epg-DD.MM.YYYY`), смена региона, плеер, авторизация, все 11 категорий, дочерние sitemap, `/faq/`,
юридические страницы. Тёмной темы и date picker на сайте нет.

## Уровни тестирования

### Unit-тесты (`tests/unit/`)
- Утилиты форматирования дат, иерархия исключений
- Разбор robots.txt и sitemap index, детектор anti-bot (challenge, капча, 403)
- Сборка `environment.properties` для Allure

### Component-тесты (`tests/component/`)
- Page Objects на сохранённой HTML-разметке; сайт не нужен, идут в CI

### Интеграционные тесты (`tests/integration/`)
- Доступность сайта, performance budget, контракты robots.txt и sitemap

### Smoke / E2E / Mobile (`tests/smoke/`, `tests/e2e/`)
- Браузерные проверки против живого сайта; без доступа без капчи пропускаются с причиной `blocked by anti-bot`

## Проверки, требующие сверки с живым DOM

Ужесточены без доступа к сайту и могут оказаться красными из-за неверной догадки, а не из-за дефекта:
- `test_seo_meta.py::test_home_page_has_meta_description` — description обязателен и длиннее 10 символов
- `test_footer_links.py::test_footer_links_have_valid_href` — href начинается с `/`, `https://`, `http://`, `mailto:` или `tel:`;
  `test_home_page_footer_links_not_empty` — в футере есть ссылки
- `test_channel_detail.py::test_channel_page_has_programs` — на `/1kanal?region=21` есть передачи EPG
- `test_schedule_navigation.py::test_navigation_from_home_to_schedule` — на главной есть `a[href='/epg']`

При первом прогоне с доступом без капчи сверить их с реальным DOM и поправить тест или селектор.

## Anti-bot

Сайт защищён servicepipe. Защита не обходится. Тест, получивший challenge/капчу/403, **пропускается** (не падает),
причина попадает в Allure-категорию «Anti-bot block», число таких пропусков печатается в конце прогона.
Для настоящего прогона e2e нужен whitelist IP или стенд без защиты (см. README, «Как запускать e2e»).

## Браузеры
- Chromium (основной)
- Firefox, WebKit (вручную, `BROWSER=...`)
- Яндекс Браузер (только локально, `make yandex`)

## Окружения
- Production: https://russia-tv.online/ (по умолчанию)
- Любой другой стенд — переменная `BASE_URL` в `.env`; отдельного списка окружений в коде нет.
