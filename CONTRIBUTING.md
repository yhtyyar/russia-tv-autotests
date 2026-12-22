# Contributing to russia-tv-tests

Thank you for your interest in contributing!

## Getting Started

1. Fork the repository
2. Clone your fork
3. Install dependencies:
   ```bash
   uv sync --extra dev
   uv run playwright install
   ```

## How to Add a New Test

### Unit Test

1. Create `tests/unit/test_<module>.py`
2. Use `pytest` and follow the existing naming conventions:
   - `Test<ClassName>` for test classes
   - `test_<action>_<condition>` for test methods
3. Run with `uv run pytest tests/unit/ -v`

### Integration Test

1. Create `tests/integration/test_<topic>.py`
2. Use the `fetch` fixture from `tests/integration/conftest.py` (an `httpx` client; it skips the test
   with `blocked by anti-bot: ...` when the site answers with a challenge/captcha page)
3. Mark with `@pytest.mark.integration`
4. Run with `uv run pytest tests/integration/ -v`

### E2E Test

1. Create `tests/e2e/test_<feature>.py`
2. Use the `page` (or `mobile_page`) fixture from `conftest.py`
3. Reuse Page Objects from `pages/`; navigate with `BasePage.goto()` — it skips the test on an anti-bot
   page. After a direct `page.goto(...)` call `await skip_if_antibot(page)` from `utils/antibot.py`
4. Build URLs from `get_settings().base_url`, never hardcode the domain
5. Mark with `@pytest.mark.e2e`; Allure feature/story/severity are derived in `conftest.py`, do not add
   `@allure.feature/story/severity` decorators
6. Run with `uv run pytest tests/e2e/ -v` (needs access without a captcha, otherwise tests are skipped)

Do not bypass the site's anti-bot protection (no stealth plugins, UA spoofing, captcha solvers).

## Code Style Guidelines

- **Type hints**: All public methods must have type annotations
- **Docstrings**: Google style (`Args`, `Returns`, `Raises`)
- **Ruff**: Run `uv run ruff check .` and `uv run ruff format .` (CI runs `ruff format --check .`)
- **MyPy**: Run `uv run mypy .`
- **Bandit**: Run `uv run bandit -r core/ pages/ utils/ config/`

## Git Workflow

1. Create a feature branch from `master`:
   ```bash
   git checkout -b feat/<short-description>
   ```
2. Follow [Conventional Commits](https://www.conventionalcommits.org/):
   - `feat(e2e): add region switch test`
   - `fix(e2e): stabilize flaky navigation test`
   - `docs(readme): update installation instructions`
3. Push your branch and open a Pull Request
4. Ensure CI passes before requesting review

## Code Review Process

- All PRs require at least one approval
- CI must be green (lint, unit, component, integration jobs; smoke is informational)
- E2E and mobile suites run manually (`workflow_dispatch`): the site blocks GitHub runners
