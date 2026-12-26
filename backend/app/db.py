"""Storage. SQLite (FTS5 trigram index) locally, PostgreSQL/Supabase (pg_trgm) in production."""
import time

from sqlalchemy import (BigInteger, Boolean, Column, Index, Integer, MetaData, Table, Text,
                        create_engine, delete, func, or_, select, text, update)
from sqlalchemy.exc import IntegrityError

from .config import get_settings
from .processing import nfc

meta = MetaData()
articles = Table(
    "articles", meta,
    Column("id", BigInteger().with_variant(Integer, "sqlite"), primary_key=True),
    Column("source", Text, nullable=False),
    Column("language", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("url", Text, nullable=False, unique=True),
    Column("image_url", Text),
    Column("category", Text, nullable=False),
    Column("is_breaking", Boolean, nullable=False),
    Column("published_ts", BigInteger),
    Column("sort_ts", BigInteger, nullable=False),
    Column("fetched_ts", BigInteger, nullable=False),
    Column("title_hash", Text, nullable=False, unique=True),
    Column("search_text", Text, nullable=False),
)
Index("articles_sort", articles.c.sort_ts)

_engine = None


def normalize_db_url(url: str) -> str:
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def engine():
    global _engine
    if _engine is None:
        url = normalize_db_url(get_settings().database_url)
        if url.startswith("sqlite"):
            _engine = create_engine(url, connect_args={"check_same_thread": False})
        else:  # prepare_threshold=None keeps Supabase's connection pooler happy
            _engine = create_engine(url, pool_pre_ping=True, connect_args={"prepare_threshold": None})
    return _engine


def reset_engine():
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None


def init_db():
    e = engine()
    meta.create_all(e)
    with e.begin() as c:
        if e.dialect.name == "sqlite":
            c.execute(text("CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5("
                           "search_text, content='articles', content_rowid='id', tokenize='trigram')"))
            c.execute(text("CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN "
                           "INSERT INTO articles_fts(rowid, search_text) VALUES (new.id, new.search_text); END"))
            c.execute(text("CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles BEGIN "
                           "INSERT INTO articles_fts(articles_fts, rowid, search_text) "
                           "VALUES ('delete', old.id, old.search_text); END"))
            c.execute(text("CREATE TRIGGER IF NOT EXISTS articles_au AFTER UPDATE ON articles BEGIN "
                           "INSERT INTO articles_fts(articles_fts, rowid, search_text) "
                           "VALUES ('delete', old.id, old.search_text); "
                           "INSERT INTO articles_fts(rowid, search_text) VALUES (new.id, new.search_text); END"))


def upsert(row: dict) -> bool:
    """Insert or update by URL. Returns True only for a new article."""
    with engine().begin() as c:
        found = c.execute(select(articles.c.id).where(articles.c.url == row["url"])).scalar()
        if found is not None:
            changes = {k: v for k, v in row.items() if k not in ("fetched_ts", "sort_ts")}
            if row["published_ts"]:
                changes["sort_ts"] = row["published_ts"]
            try:
                with c.begin_nested():
                    c.execute(update(articles).where(articles.c.id == found).values(**changes))
            except IntegrityError:
                pass
            return False
    try:
        with engine().begin() as c:
            c.execute(articles.insert().values(**row))
        return True
    except IntegrityError:  # same publisher + same headline under another URL
        return False


def purge(days: int):
    with engine().begin() as c:
        c.execute(delete(articles).where(articles.c.fetched_ts < int(time.time()) - days * 86400))


def query(allowed, q=None, source=None, language=None, category=None, breaking=False,
          ts_from=None, ts_to=None, page=1, page_size=12):
    a = articles.c
    where = [a.source.in_(list(allowed))]
    if source: where.append(a.source == source)
    if language: where.append(a.language == language)
    if category: where.append(a.category == category)
    if breaking:
        where += [a.is_breaking.is_(True), a.sort_ts >= int(time.time()) - 12 * 3600]
    if ts_from is not None: where.append(a.published_ts >= ts_from)
    if ts_to is not None: where.append(a.published_ts < ts_to)
    sqlite = engine().dialect.name == "sqlite"
    for i, term in enumerate(nfc(q or "").casefold().split()[:8]):
        if sqlite and len(term) >= 3:
            p = f"fts{i}"
            where.append(text(f"articles.id IN (SELECT rowid FROM articles_fts WHERE articles_fts MATCH :{p})")
                         .bindparams(**{p: '"' + term.replace('"', '""') + '"'}))
        else:
            where.append(a.search_text.contains(term, autoescape=True))
    cols = [a.id, a.source, a.language, a.title, a.description, a.url, a.image_url,
            a.category, a.is_breaking, a.published_ts]
    with engine().connect() as c:
        total = c.execute(select(func.count()).select_from(articles).where(*where)).scalar()
        rows = c.execute(select(*cols).where(*where).order_by(a.sort_ts.desc(), a.id.desc())
                         .offset((page - 1) * page_size).limit(page_size)).mappings().all()
    return total, [dict(r) for r in rows]


def counts() -> dict[str, int]:
    with engine().connect() as c:
        return dict(c.execute(select(articles.c.source, func.count()).group_by(articles.c.source)).all())
