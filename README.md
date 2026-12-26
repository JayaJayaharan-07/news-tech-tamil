# Seithi (செய்தி): Tamil & English news aggregator

One feed for headlines from **Daily Thanthi**, **Thanthi TV**, **Maalai Malar** (Tamil) and **DT Next** (English). Every card links to the original article on the publisher's site.

React + Vite + TypeScript + Tailwind + Lucide on the front, FastAPI on the back, SQLite locally and Supabase PostgreSQL in production.

## Read this first: status of the four feeds

Checked on 17 December 2026. The build environment could not connect to the publisher websites, so **no feed has been verified live end to end**. No publisher is switched on by default.

| Publisher | What was found | What you need to do |
|---|---|---|
| Daily Thanthi | `https://www.dailythanthi.com/feed` is reported to serve XML by an independent GitHub project. Not verified by me. | Run the feed check below. If it passes and the terms suit your use, enable it. |
| Thanthi TV | No official RSS feed or public API found. | Ask the publisher for an RSS/API feed. |
| Maalai Malar | Only old `/RSS/SectionRssFeed.aspx?...` URLs from a previous version of the site, listed on a blog about 12 years ago. No current feed confirmed. | Look for a current feed and check it, or ask the publisher. |
| DT Next | No official RSS feed or public API found. Its [Terms of Use](https://www.dtnext.in/terms-of-use) say its Publications may not be redistributed or publicly displayed, and grant no licence. | Get written permission and a feed (web.dtnext@dt.co.in is listed on their Facebook page). |

"Not found" means web searches did not turn one up; it is not proof none exists. I did not locate feed-specific terms for the other three publishers. All four belong to the Daily Thanthi group, so one permission request may cover them.

A feed being reachable is not the same as permission to republish it. Get permission before a public or commercial launch.

## Install and run locally

Needs Python 3.11+ and Node 20+.

**Terminal 1: backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

API: http://localhost:8000, interactive docs: http://localhost:8000/docs

**Terminal 2: frontend**

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Until a feed is configured you will see a screen listing the four publishers as "No feed configured". That is expected: the app never shows placeholder news.

## Connect the publishers

1. From `backend/`, with the venv active, check a feed URL:
   ```bash
   python -m app.check_feeds https://www.dailythanthi.com/feed
   ```
   It checks robots.txt, parses the feed, confirms the links are on the publisher's domain and prints a few headlines.
2. If it says `OK`, add the printed line to `backend/.env`:
   ```
   DAILYTHANTHI_FEED_URLS=https://www.dailythanthi.com/feed
   ```
   Several feeds (for example one per section) can be separated with commas.
3. Restart the backend. It fetches on startup and then every `REFRESH_MINUTES`.

If a check says `Publisher refused access`, stop there and ask the publisher. The app does not try to get around blocks.

### If a publisher gives you something else

- **RSS/Atom with a key:** set `<PUBLISHER>_AUTH_HEADER`, e.g. `DTNEXT_AUTH_HEADER=X-Api-Key: abc123`.
- **A JSON API:** override `fetch()` in that publisher's file in `backend/app/sources/` and return a list of `RawArticle`. Nothing else changes.
- **No image licence:** set `<PUBLISHER>_SHOW_IMAGES=false`.

## Project layout

```
backend/
  app/
    main.py              API routes + scheduled refresh
    service.py           runs all adapters, isolates failures
    processing.py        normalize, validate source and image URLs, categorize
    db.py                storage, dedupe, search index, pagination
    cache.py             in-memory response cache
    check_feeds.py       feed verification command
    sources/
      base.py            shared RSS adapter, robots.txt check
      dailythanthi.py  thanthitv.py  maalai_malar.py  dtnext.py
  schema.sql             PostgreSQL / Supabase schema
  tests/
  .env.example
frontend/
  src/                   App, NewsCard, ShareMenu, API client
  .env.example
```

## API

| Endpoint | Description |
|---|---|
| `GET /api/articles` | `q`, `source`, `language` (`ta`/`en`), `category`, `from`, `to` (YYYY-MM-DD, IST), `breaking`, `page`, `page_size` |
| `GET /api/sources` | The four publishers and their connection state |
| `GET /api/categories` | Category keys |
| `GET /api/health` | Health check |
| `POST /api/admin/refresh` | Fetch now. Requires `Authorization: Bearer $ADMIN_TOKEN` |

## How it works

- **Source allowlist:** an article is stored only if its link is on the adapter's own publisher domain.
- **Duplicates:** unique on canonical URL (tracking parameters removed) and on publisher + headline.
- **Copyright:** only the headline, an excerpt of at most 240 characters, the image URL and the link are stored. Images are not copied.
- **Search:** FTS5 trigram index on SQLite, `pg_trgm` on PostgreSQL. Both work with Tamil script. It matches text in the feed data; it does not translate between languages.
- **Categories** are inferred from feed tags and URL sections. Edit `CATEGORIES` in `processing.py` to tune them.
- **Breaking news** appears only if a feed tags an item as breaking, and only for 12 hours.
- **Retention:** rows are deleted `RETENTION_DAYS` after first being fetched. An item still present in a feed after that is added again.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
# same suite against a throwaway PostgreSQL database (it empties the articles table):
TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/newstest python -m pytest
```

## Deploy for free

Push the project to GitHub first.

### 1. Database: Supabase
1. Create a project at supabase.com.
2. SQL Editor: paste and run `backend/schema.sql`.
3. **Connect**: copy the **Session pooler** connection string (it works over IPv4) and put your database password in it.

### 2. Backend: Render
1. New **Web Service** from your repo.
2. Root directory `backend`, build command `pip install -r requirements.txt`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. Environment variables:
   - `DATABASE_URL` = the Supabase string
   - `CORS_ORIGINS` = your Vercel URL (fill in after step 3)
   - `ADMIN_TOKEN` = a long random string
   - your `*_FEED_URLS`
4. Health check path: `/api/health`.

Run a single instance: the scheduler and cache live in the process.

### 3. Frontend: Vercel
1. Import the same repo and set **Root Directory** to `frontend` (leaving this at the repo root is the usual cause of a Vercel 404). Framework preset: Vite.
2. Environment variable `VITE_API_URL` = your Render URL, no trailing slash.
3. Deploy, then set `CORS_ORIGINS` on Render to the Vercel URL and redeploy the backend.

### 4. Keep the news fresh
Render's free services sleep when idle, which also pauses the scheduler. Use a free cron service such as cron-job.org to call this every 15-30 minutes:

```
POST https://<your-backend>/api/admin/refresh
Header: Authorization: Bearer <ADMIN_TOKEN>
```

## Adding a publisher later

Add a file in `backend/app/sources/`, register it in `sources/__init__.py`, add its key to the `check` constraint in `schema.sql`, and give it a color in `frontend/src/publishers.ts`.
