"""Unit-тесты сборки environment.properties для Allure."""

import pytest

from config.settings import Settings
from utils.allure_env import build_environment, write_environment

pytestmark = pytest.mark.unit


def test_environment_contains_browser_base_url_and_playwright_version():
    settings = Settings(browser="firefox", base_url="https://example.org/", headless=False)

    env = build_environment(settings, env={})

    assert env["Browser"] == "firefox"
    assert env["Base.url"] == "https://example.org/"
    assert env["Headless"] == "false"
    assert env["Playwright"], "Версия Playwright не определена"
    assert "Commit" not in env


def test_environment_includes_ci_branch_and_commit():
    env = build_environment(Settings(), env={"GITHUB_SHA": "abc123", "GITHUB_REF_NAME": "master"})

    assert env["Branch"] == "master"
    assert env["Commit"] == "abc123"


def test_write_environment_creates_properties_file(tmp_path):
    path = write_environment(tmp_path / "nested", Settings(browser="webkit"))

    assert path.name == "environment.properties"
    assert "Browser=webkit" in path.read_text(encoding="utf-8").splitlines()
