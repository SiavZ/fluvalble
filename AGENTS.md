# AGENTS.md

Guidance for AI coding agents (Hermes, Claude Code, Codex, Cursor, etc.)
working in this repository. Read this before you start changing code.

## Project at a glance

- **What:** Home Assistant custom integration for Fluval aquarium LED
  lights over BLE, and over local Wi-Fi for AquaSky 3.0 (experimental).
- **Language:** Python 3.11 / 3.12.
- **Framework:** Home Assistant core APIs (`homeassistant.components.bluetooth`,
  `ConfigEntry`, `Platform`).
- **Test framework:** `pytest` + `pytest-asyncio`.
- **Lint/format:** `ruff` (lint + format). Mypy runs in CI as a soft
  check (not yet gating).
- **Coverage floor:** 33% (`fail_under` in `pyproject.toml`). The suite
  reaches about 87%, entity platforms included, with Home Assistant stubbed
  in `tests/conftest.py`.
- **Branch model:** The repository currently uses `main`. Create a feature
  branch in your fork and open a PR to `main`; never push directly to `main`.

## Where to look

| Concern | Path |
|---|---|
| Integration entry point, platforms, lifecycle | `custom_components/fluvalble/__init__.py` |
| BLE client (connection, read/write) | `custom_components/fluvalble/core/client.py` |
| Device state machine | `custom_components/fluvalble/core/device.py` |
| Fluval packet encryption | `custom_components/fluvalble/core/encryption.py` |
| Command bytes, CBOR keys, packets and decoders | `custom_components/fluvalble/core/protocol.py`; schedule packets in `core/schedule_colours.py`, preview packets in `core/device.py`, effect IDs in `core/effects.py` |
| Product table | `custom_components/fluvalble/core/products.py` |
| Local Wi-Fi (MQTT) for AquaSky 3.0 | `custom_components/fluvalble/wifi_setup.py`, `core/mqtt_*.py` |
| HA config flow | `custom_components/fluvalble/config_flow.py` |
| Entities (light, switch, number, select, sensor, binary_sensor, button, scene) | `custom_components/fluvalble/{light,switch,number,select,sensor,binary_sensor,button,scene}.py` |
| Schedule writing and the card's websocket commands | `custom_components/fluvalble/schedule_editor.py`; the read command `fluvalble/get_schedule` and the actions are in `__init__.py` |
| Dashboard card (one file, no build step) | `custom_components/fluvalble/www/schedule-colours.js` |
| Card checks in a real browser | `scripts/check_schedule_card_browser.py` |
| Tests | `tests/` |
| CI | `.github/workflows/ci.yml`, `dev-to-master.yml`, `release.yml`, `security.yml`, `scorecard.yml` |

## Commands an agent will need

```bash
# Run the test suite (must pass)
pytest tests/ -v

# Lint + format check
ruff check custom_components/ tests/
ruff format --check custom_components/ tests/

# Auto-format the codebase
ruff format custom_components/ tests/

# Type-check (soft, not gating)
mypy custom_components/fluvalble/

# Coverage report
pytest tests/ --cov=custom_components/fluvalble --cov-report=term-missing

# Dashboard card checks (needs: pip install playwright && playwright install chromium)
python scripts/check_schedule_card_browser.py
```

## What agents must NOT do

- **Do not** push directly to `main`. All changes go through a feature branch
  in a fork and a PR to `main`.
- **Do not** change the BLE protocol implementation
  (`core/encryption.py`, `core/protocol.py`, `core/effects.py`,
  `core/mqtt_provisioning.py`, the packets in `core/schedule_colours.py`, the
  preview packets in `core/device.py`, the UUIDs in `core/client.py` and
  `core/discovery.py`) without a protocol capture or hardware
  verification. See `docs/bug-triage.md` for resolved-issue evidence and
  the remaining hardware-validation boundaries.
- **Do not** bump the `version` in `manifest.json` without also
  updating `CHANGELOG.md` and adding `docs/releases/vX.Y.Z.md` (see
  `docs/releases/README.md`); the tests check that file.
- **Do not** edit the existing `dev-to-master.yml` or `release.yml`
  workflows without a maintainer review — they own the release train.
- **Do not** add new top-level dependencies to `manifest.json` without
  considering whether they should be `requirements` (run-time) or
  dev-only (kept in `requirements.txt`).
- **Do not** rename the integration domain (`fluvalble`). It is the
  config-flow key and HACS identifier.

## What agents SHOULD do

- Read `docs/bug-triage.md` before assuming an open issue is unfixed.
- Add a unit test for any new behaviour in `core/`, `__init__.py`, or
  any of the entity platforms.
- Add a check to `scripts/check_schedule_card_browser.py` for any new
  behaviour of the dashboard card, and see it fail with that behaviour
  broken. `docs/technical-reference.md` → "Dashboard card" says how the
  card works.
- Keep the public BLE interface (anything in `core/`) backward
  compatible — the config flow and platforms depend on it.
- Prefer editing an existing file to creating a new one unless the new
  file has a clear single concern.

## Verifying a change

Before handing a change back to the maintainer, run:

```bash
pytest tests/ -v
ruff check custom_components/ tests/
ruff format --check custom_components/ tests/
```

All three must pass. If the change touched a platform file
(`switch.py`, `number.py`, etc.) or the config flow, also re-read the
relevant section of `README.md` and update it if the user-visible
behaviour changed. If it touched the dashboard card, also run the card
checks; CI runs them in Chromium.

## Background

- Reverse-engineering credits and protocol sources are in
  `README.md` → "How it works".
- `docs/bug-triage.md` records two user bugs that are fixed and closed,
  and what still needs a check on real hardware. Mark AI changes to that
  behaviour "experimental" in the PR description and hold them for
  maintainer review.
