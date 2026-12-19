"""Распознавание ответов anti-bot защиты сайта вместо настоящего контента.

Сайт стоит за защитой servicepipe: IP облачных раннеров (GitHub Actions) и части
провайдеров получают JS-challenge или страницу «403 – Доступ запрещён» со статусом 200.
Проверять статус-код и время такого ответа бессмысленно — тест обязан это распознать
и пропуститься с понятной причиной, а не «пройти» на странице блокировки.
"""

_MARKERS: tuple[tuple[str, str], ...] = (
    ("servicepipe.tech", "JS-challenge servicepipe"),
    ("js-challenge-loader", "JS-challenge servicepipe"),
    ("403 – Доступ запрещён", "страница блокировки 403"),
)


def detect_antibot(body: str) -> str | None:
    """Определить, что тело ответа — заглушка anti-bot, а не страница сайта.

    Args:
        body: Текст HTTP-ответа.

    Returns:
        Описание заглушки или None, если это обычный контент.
    """
    head = body[:4096]
    for marker, reason in _MARKERS:
        if marker in head:
            return reason
    return None
