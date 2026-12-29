# Page Objects

Все страницы наследуют `BasePage`. Локаторы — прямые (`page.locator(...)`), ожидания — через `expect`.
«Самолечения» селекторов нет: если селектор сломался, тест должен упасть, а не найти другой элемент.
Селекторы сверены с живым сайтом при последней ручной проверке (см. `CLAUDE.md`); с IP, на котором сайт
отдаёт капчу, актуальность DOM автоматически не проверяется.

## BasePage

`core/base_page.py`

Абстрактный базовый класс:
- `goto()` — навигация с retry при сетевых ошибках, оформлена шагом Allure; после загрузки распознаёт заглушку
  anti-bot (challenge, капча, 403) и пропускает тест с причиной `blocked by anti-bot: …`
- `wait_for_load(state)` — ожидание состояния загрузки (по умолчанию `domcontentloaded`)
- `is_element_visible(selector)` — видимость первого совпавшего элемента, без ожидания
- `click()`, `fill()`, `get_text()` — общие взаимодействия
- `is_cookie_banner_visible()`, `accept_cookies()` — cookie-баннер
- `is_footer_visible()` — наличие футера
- `get_meta_tags()` — SEO meta-теги (title, description, og:*, canonical)
- `take_screenshot(name)` — скриншот всей страницы

## HomePage

`pages/home_page.py`

- `expect_channels_loaded()` — ожидание карточек каналов
- `get_visible_channels()`, `visible_channel_cards()` — карточки каналов (данные / локатор для `expect`);
  `channel_card(name)` — карточка по точному названию, `card_program(name)` — передача на ней
- `get_categories()` — названия жанровых категорий (без повторов)
- `select_category(name)` — клик по категории
- `search_input` — локатор поля поиска; `search(query)` — ввод и Enter; `is_search_visible()` — дождаться поля
- `search_results()`, `get_search_results()` — строки выпадающего списка поиска (локатор / данные);
  `open_search_result(name)` — открыть канал из списка
- `toggle_favorite(channel)`, `favorite_mark(channel)` — нажать на звезду / закрашенная звезда для `expect`
- `region_input`, `select_region(name)` — поле региона / выбрать регион и дождаться перехода
- `wait_search_debounce()` — пауза debounce для проверок «ничего не изменилось»
- `click_load_more()` — «Загрузить еще»
- `get_footer_links()` — ссылки футера (text, href)
- `is_empty_state_visible()` — состояние «нет результатов»
- Мобильные: `open_mobile_search()`, `close_mobile_search()`, `is_mobile_search_overlay_visible()`,
  `open_burger_menu()`, `close_burger_menu()`, `is_burger_menu_open()`, `get_menu_items()`, `click_first_channel()`

## SchedulePage

`pages/schedule_page.py` (путь `/epg`)

- `get_channel_links()` — ссылки каналов на странице расписания

Переключения дней EPG и других элементов расписания в Page Object пока нет — см. `docs/TEST_PLAN.md`.

## ChannelPage

`pages/channel_page.py` (путь `/{slug}?region={id}`)

- `open_channel(slug, region_id)` — открыть страницу канала
- `get_channel_name()`, `name_heading` — название канала (текст / локатор для `expect`)
- `expect_programs_loaded()` — дождаться передач EPG
- `get_programs()` — передачи EPG (время + название)
- `is_current_program_visible()` — индикатор текущей передачи
