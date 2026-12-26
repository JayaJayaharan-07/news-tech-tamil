import asyncio
import hmac
import logging
from contextlib import asynccontextmanager, suppress
from datetime import date, datetime, time, timedelta
from datetime import timezone as tz

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from . import db, service
from .cache import cache
from .config import get_settings
from .processing import CATEGORIES
from .sources import SOURCES

logging.basicConfig(level=logging.INFO)
IST = tz(timedelta(hours=5, minutes=30))


async def scheduler():
    while True:
        try:
            await asyncio.to_thread(service.refresh_all)
        except Exception:
            logging.getLogger("seithi").exception("scheduled refresh failed")
        await asyncio.sleep(get_settings().refresh_minutes * 60)


@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    task = asyncio.create_task(scheduler()) if get_settings().scheduler_enabled else None
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Seithi: Tamil & English news aggregator", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in get_settings().cors_origins.split(",") if o.strip()],
    allow_methods=["GET"],
)


@app.api_route("/api/health", methods=["GET", "HEAD"])
def health():
    return {"ok": True}


@app.get("/api/sources")
def sources():
    n = db.counts()
    out = []
    for s in SOURCES.values():
        st = service.status.get(s.key)
        state = "not_configured" if not s.configured else "error" if st and not st["ok"] else "connected" if st else "pending"
        out.append({"key": s.key, "name": s.name, "language": s.language, "homepage": s.homepage,
                    "state": state, "articles": n.get(s.key, 0)})
    return out


@app.get("/api/categories")
def categories():
    return [*CATEGORIES, "other"]


@app.get("/api/articles")
def list_articles(
    q: str | None = Query(None, max_length=200),
    source: str | None = None,
    language: str | None = Query(None, pattern="^(ta|en)$"),
    category: str | None = None,
    breaking: bool = False,
    date_from: date | None = Query(None, alias="from"),
    date_to: date | None = Query(None, alias="to"),
    page: int = Query(1, ge=1, le=10000),
    page_size: int = Query(12, ge=1, le=50),
):
    if source and source not in SOURCES:
        raise HTTPException(400, "Unknown publisher")
    if category and category not in (*CATEGORIES, "other"):
        raise HTTPException(400, "Unknown category")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "'from' must not be after 'to'")
    start = lambda d: int(datetime.combine(d, time.min, IST).timestamp())
    args = dict(q=q, source=source, language=language, category=category, breaking=breaking,
                ts_from=start(date_from) if date_from else None,
                ts_to=start(date_to + timedelta(days=1)) if date_to else None,
                page=page, page_size=page_size)
    key = tuple(args.values())
    if (hit := cache.get(key)) is not None:
        return hit
    total, rows = db.query(SOURCES.keys(), **args)
    for r in rows:
        r["publisher"] = SOURCES[r["source"]].name
    result = {"items": rows, "total": total, "page": page, "page_size": page_size,
              "pages": -(-total // page_size)}
    cache.set(key, result, get_settings().cache_seconds)
    return result


@app.post("/api/admin/refresh")
def admin_refresh(authorization: str = Header("")):
    token = get_settings().admin_token
    if not token or not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(401, "Invalid or missing admin token")
    return service.refresh_all()
