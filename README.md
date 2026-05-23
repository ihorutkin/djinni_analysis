# Djinni Job Alert

A service for scraping job listings from [djinni.co](https://djinni.co/jobs/), exposing a REST API for searching them, and a Telegram bot for personalized notifications about new jobs matching user-defined keywords.

## Features

- **Scraper** for Djinni jobs: concurrent page fetching with a request limit via `asyncio.Semaphore`, automatic detection of total page count from the pagination block.
- **REST API** (FastAPI):
  - `POST /jobs/scrape` — manually trigger a scrape.
  - `GET /jobs/` — list jobs with pagination and filters (`company`, `location`, `min_salary`, `max_salary`, `work_mode`).
  - `GET /jobs/{id}` — detailed info on a single job.
  - `POST /notifications/notify_all` — manually fan out notifications to subscribers.
- **Telegram bot**:
  - `/start` — subscribe with keywords.
  - `/resubscribe` — change your keywords.
  - FSM dialog for keyword entry (built on aiogram 3).
- **Scheduler** (background task): every 3 minutes scrapes the first page of Djinni and sends new matching jobs to each subscriber.
- **Duplicate protection**: a job is never sent to the same user twice (tracked via the `sent_notifications` table).
- **Database migrations** via Alembic.

## Stack

| Layer | Technology |
|---|---|
| Web framework | FastAPI |
| ASGI server | Uvicorn |
| Database | SQLite via SQLAlchemy 2.0 (async, `aiosqlite`) |
| Migrations | Alembic |
| HTTP client | httpx (async) |
| HTML parsing | BeautifulSoup 4 |
| Data validation | Pydantic v2 |
| Telegram bot | aiogram 3 |
| Configuration | python-dotenv |

## Project structure

```
djinni_analysis/
├── alembic/                   # Alembic migrations
│   └── versions/
├── bot/                       # Telegram bot (aiogram)
│   ├── __init__.py
│   ├── bot.py                 # Bot + Dispatcher instantiation
│   ├── handlers.py            # /start, /resubscribe handlers
│   └── states.py              # FSM states
├── config.py                  # .env loading, BOT_TOKEN retrieval
├── crud.py                    # DB operations (Job, Subscription, SentNotification)
├── database.py                # async engine + SessionLocal
├── main.py                    # FastAPI entry point, lifespan
├── models.py                  # SQLAlchemy models
├── normalization.py           # data cleaning, parsing, format_job for Telegram
├── routes.py                  # HTTP routes
├── scheduler.py               # background tasks (periodic scrape + notify)
├── schemas.py                 # Pydantic schemas (request/response)
├── scraper.py                 # HTTP scraping of Djinni pages + card parsing
├── services.py                # business logic (scrape_and_save, notify_subscriber)
├── alembic.ini
├── requirements.txt
└── .env                       # secrets (gitignored)
```

### Architectural layers

- **`scraper.py`** — HTTP + HTML only. Knows nothing about the database.
- **`normalization.py`** — raw data cleaning, regex extractors (experience, language), formatting for Telegram.
- **`crud.py`** — all DB operations. Knows nothing about HTTP or Telegram.
- **`services.py`** — orchestration: calls scraper → normalization → crud.
- **`routes.py`** — HTTP only. Calls services, returns Pydantic schemas.
- **`scheduler.py`** — background loops.
- **`bot/`** — Telegram bot as an isolated subpackage.

## Prerequisites

- Python **3.11+** (uses `asyncio.TaskGroup`, `Mapped[...]` syntax, native `tuple[T, U]`)
- Telegram Bot Token (get one from [@BotFather](https://t.me/BotFather))

## Installation

### 1. Clone the repository

```powershell
git clone <repo-url> djinni_analysis
cd djinni_analysis
```

### 2. Create a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create `.env`

Create a `.env` file in the project root:

```
TELEGRAM_BOT_TOKEN=123456789:AAEhBOTtokenABCxyz
```

> **How to get a token:** message [@BotFather](https://t.me/BotFather) in Telegram → `/newbot` → pick a name and username → receive your token.

### 5. Apply migrations

```bash
alembic upgrade head
```

This creates `djinni_analysis.db` with tables `jobs`, `subscriptions`, `sent_notifications`.

## Running

### Local run via Uvicorn

```bash
uvicorn main:app --reload
```

- `--reload` — auto-reload on file changes (development).
- Server listens on `http://127.0.0.1:8000`.
- The bot starts automatically alongside FastAPI via the `lifespan` hook.

### Verifying it works

- **Swagger UI:** http://127.0.0.1:8000/docs — interactive API docs.
- **Telegram:** send `/start` to your bot → reply with keywords separated by commas (e.g. `python, junior, react`).
- **Console logs:** show HTTP requests, bot updates, and scheduler activity in one place.

## Development commands

### Working with migrations

| Command | What it does |
|---|---|
| `alembic revision --autogenerate -m "message"` | Generate a migration from current model state |
| `alembic upgrade head` | Apply all pending migrations |
| `alembic downgrade -1` | Roll back one migration |
| `alembic current` | Show current DB revision |
| `alembic history` | List all migrations |

> **SQLite + Alembic:** schema-altering operations (adding a unique constraint, renaming a column) require **batch mode**. Make sure `alembic/env.py` passes `render_as_batch=True` to `context.configure(...)`.

### Reset the database

```bash
# Delete the file and recreate from scratch:
rm djinni_analysis.db
alembic upgrade head
```

### Killing stuck processes

When running with `--reload`, processes occasionally don't exit cleanly (a zombie uvicorn holding onto the bot session → `TelegramConflictError` on next start). If you see that error:

**Windows:**
```powershell
taskkill /F /IM python.exe
```

**Linux/macOS:**
```bash
pkill -f uvicorn
```

## API examples

### Trigger a scrape

```bash
# All pages (~5–10 min):
curl -X POST http://127.0.0.1:8000/jobs/scrape

# Only the first 5 pages (fast, for testing):
curl -X POST "http://127.0.0.1:8000/jobs/scrape?max_pages=5"
```

### List jobs with a filter

```bash
curl "http://127.0.0.1:8000/jobs/?company=Gismart&page=1&per_page=10"
```

Response:
```json
{
  "jobs": [...],
  "page": 1,
  "per_page": 10,
  "total_pages": 1,
  "total_items": 3,
  "prev_page": null,
  "next_page": null
}
```

### Fetch a single job by ID

```bash
curl http://127.0.0.1:8000/jobs/42
```

## How the Telegram bot works

```
1. User sends /start
   ↓
2. Bot checks DB: is there an existing subscription?
   - Yes → "you're already subscribed to: ..., send /resubscribe to change"
   - No  → enters waiting_for_keywords state, asks for keywords
   ↓
3. User replies: "python, junior, react"
   ↓
4. Bot validates and stores into subscriptions (chat_id, keywords)
   ↓
5. Every 3 minutes the scheduler:
   - scrapes the first page of Djinni
   - stores new jobs into the jobs table
   - for each subscription, looks up matches (WHERE title LIKE %kw% OR description LIKE %kw%)
   - excludes already-sent jobs (via sent_notifications)
   - sends matching jobs as Telegram messages
   - writes each sent job into sent_notifications (so it isn't sent again)
```

## Scheduler configuration

Parameters live in `scheduler.py`:

| Parameter | Value | Meaning |
|---|---|---|
| `SCRAPE_INTERVAL` | `180` seconds | How often to scrape (3 min) |
| `QUICK_SCRAPE_PAGES` | `1` | Number of pages per quick scrape |

> **Why only 1 page every 3 minutes:** Djinni sorts jobs by publication date, so anything new is always on page 1. Scraping all 576 pages every 3 minutes is a guaranteed way to get IP-banned.

## Logging

Configured in `main.py` via `logging.basicConfig(level=logging.INFO)`. Format:

```
2026-05-23 19:12:58,096 [INFO] crud: Subscription created for chat_id=1344071988
```

Levels in use:
- `INFO` — normal lifecycle events (scrape start, subscription created).
- `ERROR` — failures with traceback (via `logger.exception(...)`).

For verbose SQL output — `database.py` has `echo=True` on the engine.

## Security

- `.env` is in `.gitignore` — the bot token won't leak into git.
- If the token is compromised — rotate via @BotFather: `/mybots` → bot → `API Token` → `Revoke current token`.
- **Never print the token** to logs (`print(BOT_TOKEN)` is the most common mistake).

## Known limitations

- **SQLite** — limited concurrent writes. For production, consider migrating to PostgreSQL (update the URL in `database.py` and `alembic.ini`).
- **Polling-mode bot** — incompatible with `--workers 2+`. Multi-worker production needs webhooks.
- **Scraper depends on Djinni's HTML** — if they change CSS class names, selectors in `scraper.py` will need updating.
- **Salary parsing** — not yet implemented (`min_salary`/`max_salary` are always `None`). Numeric salary is only available on individual job pages, not the listing.

## Roadmap

- [ ] `/unsubscribe`, `/status`, `/help` bot commands.
- [ ] Bot command menu via `bot.set_my_commands`.
- [ ] Numeric salary parsing from individual job pages.
- [ ] Mark inactive subscriptions (user blocked the bot).
- [ ] Migrate to PostgreSQL.
- [ ] Webhooks instead of polling.
- [ ] Unit tests for `parse_job_card`, `normalize_job`, `find_matching_jobs`.

## License

MIT (replace with your preferred license).
