# Contributing

Thanks for your interest in the Fluval BLE Home Assistant integration.
This project is small and friendly — please open an issue or discussion
before sending a large change so we can agree on direction first.

## Branch workflow

This repository currently uses `main` as its integration branch:

- Create a feature or fix branch in your fork and open a PR against `main`.
  Never push directly to upstream `main`.
- Feature/fix branches follow the `feature/<slug>` or `fix/<slug>`
  convention; AI-driven branches follow `claude/<slug>`.
- If a maintainer later creates a `dev` branch, CI will require ordinary work
  to target it before promotion to `main`. Until then, `main` is the correct
  PR base.

## Local development

```bash
# 1. Install dev tooling
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pre-commit
pre-commit install

# 2. Run the test suite
pytest tests/ -v

# 3. Lint + format
ruff check custom_components/ tests/
ruff format --check custom_components/ tests/

# 4. Only for a change to the dashboard card: check it in a real browser
pip install playwright && playwright install chromium
python scripts/check_schedule_card_browser.py
```

## Tests

- New behaviour **must** come with a unit test. We use `pytest` and
  `pytest-asyncio`.
- New behaviour of the dashboard card
  (`custom_components/fluvalble/www/schedule-colours.js`) comes with a check in
  `scripts/check_schedule_card_browser.py`. It uses no Home Assistant and no
  light.
- Keep the suite green. All CI jobs should pass before a PR is merged;
  the mypy job only reports.
- Coverage must remain at or above the floor in `pyproject.toml`
  (currently 33%; the suite reaches about 87%).

## Code style

- Ruff enforces the style — there is no separate style guide. Run
  `ruff format` before committing.
- Type hints are encouraged but not yet enforced. Mypy runs in CI as a
  soft check.

## Reporting bugs

Before opening a new issue, please check the open issues and the
`docs/bug-triage.md` document. When you do open an issue, include:

1. Integration version (Settings → Devices & services → ⓘ)
2. Lamp model (Plant 3.0, Aquasky 2.0, etc.)
3. Bluetooth adapter (built-in, ESP32 proxy, etc.)
4. A debug log snippet with `custom_components.fluvalble: debug` enabled
5. The exact steps to reproduce

## Release process

Releases are tag-driven. The maintainer:

1. Renames the `[Unreleased]` section of `CHANGELOG.md` to
   `[X.Y.Z] - YYYY-MM-DD`.
2. Bumps `version` in `custom_components/fluvalble/manifest.json` and adds
   `docs/releases/vX.Y.Z.md`, which starts with `# Fluval BLE vX.Y.Z` (see
   `docs/releases/README.md`). Without that file the tests and `release.yml`
   fail.
3. Merges the release-preparation PR into `main`.
4. Tags that merge commit: `git tag v0.0.X && git push --tags`.
5. The `release.yml` workflow builds the release assets and publishes
   a GitHub release.

## License

By contributing, you agree that your contributions will be licensed
under the Apache License 2.0 (see `LICENSE`).
