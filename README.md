# Browser Automation Engine (Playwright)

> **Disclaimer.** This project was created solely for educational purposes and to demonstrate the architecture of browser automation. The author does not encourage violating the Terms of Service of any third-party platform. Automating actions on LinkedIn or similar sites may violate their ToS and can lead to account restrictions. Use it at your own risk, only with accounts you own, and keep volumes low.

A small, modular framework for scripting resilient browser workflows with
[Playwright](https://playwright.dev/python/). LinkedIn is included as a single
example adapter (search → like / follow / connect), while the engine pieces
(session lifecycle, pacing, stuck detection, deduplicating storage) are
platform-agnostic.

## Features

- **Persistent browser profile** – log in once manually; the session is reused on later runs (no credentials are stored in code).
- **Generic action loop** – `ActionRunner` implements a shared harvest loop (scrolling, stuck detection with escalating recovery, overlay dismissal) driven by a small `ActionSpec` protocol, so new actions only supply platform-specific hooks.
- **Rate limiting & human-like pacing** – randomized pauses between actions, queries and result pages; per-query caps (all configurable in `config.py`).
- **Lifecycle management** – a single `Session` owns the browser context/page; the page or whole context is recycled after N actions and the previous URL is restored.
- **Idempotent storage** – processed items are persisted to JSON sets, so re-runs never repeat an action.
- **Isolated selectors** – all DOM locators live in `locators/`, separated from the logic. They support both English and Russian UI labels.

## Architecture

```
main.py               entry point: login → like → follow → connect
config.py             queries, limits, pauses, file paths
core/
  lifecycle.py        Session: context/page ownership, recycle, health probe
  browser.py          Playwright start/stop
  session.py          manual first-run login, session validation
  navigation.py       Navigator: search URL variants, scrolling, page readiness
  behavior.py         safe clicks, overlay dismissal, recycle budget, stuck escalation
  storage.py          JSON-backed sets of processed items
actions/
  runner.py           shared harvest loop (ActionRunner / ActionSpec)
  like_action.py      like posts found by search
  follow_action.py    follow companies / people
  connect_action.py   send connection requests (text-based button lookup)
locators/
  linkedin_locators.py  platform-specific selectors (the "adapter" layer)
```

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Setup

```powershell
uv sync
uv run playwright install chromium
```

> **Windows + OneDrive tip:** if `uv sync` fails with `Access is denied` while
> replacing `.venv`, keep the environment outside OneDrive:
> `$env:UV_PROJECT_ENVIRONMENT = "C:\venvs\linkedin"` before running `uv` commands.

Without uv:

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install "playwright>=1.59.0"
playwright install chromium
```

## Configuration

Edit [`config.py`](config.py):

| Setting | Meaning |
|---|---|
| `LIKES_QUERIES`, `FOLLOWS_QUERIES`, `CONNECT_QUERIES` | search queries per action |
| `LIKES_PER_QUERY`, `FOLLOWS_PER_QUERY`, `CONNECTS_PER_QUERY` | caps per query (start small, e.g. 3–5) |
| `PAUSE_BETWEEN_ACTIONS/QUERIES/VARIANTS` | random delay ranges (seconds) |
| `RECYCLE_EVERY_N_ACTIONS` | recycle the browser context after N actions |
| `FIRST_RUN_WAIT` | seconds allowed for manual login on the first run |

## Usage

```bash
uv run python main.py
```

1. **First run:** a Chromium window opens on the login page. Sign in manually (including any 2FA). The session is stored in `profiles/linkedin/`. After login you can press `Ctrl+C` and start again to skip the remaining wait.
2. **Next runs:** the saved profile is reused automatically. If the session expires, delete `profiles/` and sign in again.
3. To run only some actions, comment out the corresponding calls (`bot.like()`, `bot.follow()`, `bot.connect()`) in `main.py`.

Press `Ctrl+C` at any time for a graceful shutdown.

## Security & privacy

- No credentials, cookies, or tokens are kept in the code. Authentication lives only in the local browser profile.
- `profiles/` (browser session) and `data/` (processed items) are git-ignored. **Never commit them.**
- Before publishing a fork, check your history for secrets (e.g. the `li_at` cookie): `git log --all -p | grep -i li_at`.

## Roadmap

Ideas for taking this from a script toward a production-style service:

- [ ] Platform-agnostic adapter interface; move selectors/scenarios into config files or plugins
- [ ] Task queue (Celery + Redis/RabbitMQ) for scheduled and distributed runs
- [ ] PostgreSQL for action logs, per-account state and rate-limit accounting
- [ ] Per-account storage namespaces (currently shared across profiles)
- [ ] Docker image and CI
- [ ] Unit tests and structured logging
