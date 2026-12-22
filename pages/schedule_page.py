"""Page Object страницы расписания russia-tv.online."""

from core.base_page import BasePage


class SchedulePage(BasePage):
    """Page Object для просмотра телепрограммы."""

    @property
    def path(self) -> str:
        return "/epg"

    CHANNEL_LINKS = "a[href*='region=']"

    async def get_channel_links(self) -> list[dict[str, str]]:
        """Получить список ссылок каналов на странице расписания.

        Returns:
            Список словарей с данными каналов.
        """
        items = await self.page.query_selector_all(self.CHANNEL_LINKS)
        channels = []
        for item in items:
            text = await item.inner_text() or ""
            lines = [line.strip() for line in text.split("\n") if line.strip()]
            name = lines[-1] if lines else ""
            href = await item.get_attribute("href") or ""
            channels.append({"name": name, "href": href})
        return channels
