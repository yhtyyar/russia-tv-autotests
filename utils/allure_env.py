"""Файл environment.properties для Allure: браузер, стенд, версии — берутся из фактического запуска."""

import os
import platform
from importlib.metadata import version
from pathlib import Path

from config.settings import Settings


def build_environment(settings: Settings, env: dict[str, str] | None = None) -> dict[str, str]:
    """Собрать пары ключ-значение окружения прогона.

    Args:
        settings: Настройки прогона (браузер, base_url).
        env: Переменные окружения (по умолчанию os.environ); из них берутся ветка и коммит CI.

    Returns:
        Упорядоченный словарь для environment.properties.
    """
    env = dict(os.environ) if env is None else env
    result = {
        "Base.url": settings.base_url,
        "Browser": settings.browser,
        "Headless": str(settings.headless).lower(),
        "Playwright": version("playwright"),
        "Python": platform.python_version(),
        "OS": platform.platform(),
    }
    if env.get("GITHUB_SHA"):
        result["Branch"] = env.get("GITHUB_REF_NAME", "")
        result["Commit"] = env["GITHUB_SHA"]
    return result


def write_environment(results_dir: Path, settings: Settings) -> Path:
    """Записать environment.properties в каталог Allure results.

    Args:
        results_dir: Каталог allure-results.
        settings: Настройки прогона.

    Returns:
        Путь к записанному файлу.
    """
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / "environment.properties"
    lines = (f"{key}={value}" for key, value in build_environment(settings).items())
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
