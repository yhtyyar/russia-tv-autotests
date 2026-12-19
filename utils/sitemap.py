"""Разбор robots.txt и sitemap index (протокол sitemaps.org) в типизированные модели.

Используется контрактными тестами: публичные ответы сайта проверяются по схеме,
а не только по статус-коду.
"""

from defusedxml import ElementTree
from pydantic import BaseModel, Field, HttpUrl

SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
MAX_ENTRIES = 50_000  # лимит протокола sitemaps.org на один файл


class SitemapRef(BaseModel):
    """Ссылка на дочерний sitemap внутри индекса."""

    loc: HttpUrl
    lastmod: str | None = None


class SitemapIndex(BaseModel):
    """Корневой sitemap index."""

    sitemaps: list[SitemapRef] = Field(min_length=1, max_length=MAX_ENTRIES)


class RobotsTxt(BaseModel):
    """Значимые для проверок директивы robots.txt (группа ``User-agent: *``)."""

    disallow: list[str]
    allow: list[str]
    sitemaps: list[HttpUrl]


def parse_sitemap_index(xml_text: str) -> SitemapIndex:
    """Разобрать XML sitemap index.

    Args:
        xml_text: Тело ответа /sitemap.xml.

    Returns:
        Провалидированная модель индекса.

    Raises:
        ValueError: Если ответ не XML или корень не ``sitemapindex`` из пространства sitemaps.org.
        pydantic.ValidationError: Если записи не соответствуют схеме.
    """
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise ValueError(f"Ответ не является XML: {exc}") from exc
    if root.tag != f"{{{SITEMAP_NS}}}sitemapindex":
        raise ValueError(f"Ожидался {{{SITEMAP_NS}}}sitemapindex, получен {root.tag}")
    entries: list[dict[str, str | None]] = []
    for node in root.findall(f"{{{SITEMAP_NS}}}sitemap"):
        entries.append(
            {
                "loc": (node.findtext(f"{{{SITEMAP_NS}}}loc") or "").strip(),
                "lastmod": node.findtext(f"{{{SITEMAP_NS}}}lastmod"),
            }
        )
    return SitemapIndex.model_validate({"sitemaps": entries})


def parse_robots_txt(text: str) -> RobotsTxt:
    """Разобрать robots.txt: правила общей группы и директивы Sitemap.

    Args:
        text: Тело ответа /robots.txt.

    Returns:
        Модель с правилами для ``User-agent: *`` и ссылками на sitemap.
    """
    disallow: list[str] = []
    allow: list[str] = []
    sitemaps: list[str] = []
    in_wildcard_group = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            in_wildcard_group = value == "*"
        elif key == "sitemap":
            sitemaps.append(value)
        elif in_wildcard_group and key == "disallow" and value:
            disallow.append(value)
        elif in_wildcard_group and key == "allow" and value:
            allow.append(value)
    return RobotsTxt.model_validate({"disallow": disallow, "allow": allow, "sitemaps": sitemaps})
