"""Backend tests. Feeds are served by httpx.MockTransport: no network, no real articles.
Runs on SQLite by default; set TEST_DATABASE_URL to run the same suite on PostgreSQL."""
import os
import time
from email.utils import formatdate

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import db, service
from app.cache import cache
from app.config import get_settings
from app.main import app
from app.processing import normalize
from app.sources import SOURCES
from app.sources.base import RawArticle, SourceError

NOW = int(time.time())


def rss(items):
    body = "".join(
        f"""<item><title>{t}</title><link>{link}</link><description>{d}</description>
        <category>{c}</category><pubDate>{formatdate(NOW - age)}</pubDate>
        <media:content url="{img}" medium="image"/></item>""" for t, link, d, c, img, age in items)
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" '
            'xmlns:media="http://search.yahoo.com/mrss/"><channel><title>t</title>'
            + body + "</channel></rss>").encode()


FEEDS = {
    "www.dailythanthi.com": rss([
        ("சென்னையில் கனமழை", "https://www.dailythanthi.com/news/tamilnadu/a", "விளக்கம்", "தமிழ்நாடு", "https://img.example.com/a.jpg", 100),
        ("BBC story", "https://www.bbc.com/news/x", "x", "World", "", 100),
    ]),
    "www.thanthitv.com": rss([("கிரிக்கெட் போட்டி", "https://www.thanthitv.com/sports/b", "d", "Breaking", "http://insecure.example.com/b.jpg", 200)]),
    "www.maalaimalar.com": rss([("புதிய சினிமா", "https://www.maalaimalar.com/cinema/c", "d", "சினிமா", "https://img.example.com/c.jpg", 300)]),
    "www.dtnext.in": rss([("Markets close higher", "https://www.dtnext.in/news/business/d?utm_source=rss", "word " * 200, "Business", "https://img.example.com/d.jpg", 400)]),
}


def handler(request):
    if request.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(200, content=FEEDS[request.url.host])


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path}/t.db"))
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    for s in SOURCES.values():
        monkeypatch.setenv(f"{s.env_prefix}_FEED_URLS", s.homepage + "test-feed")
        monkeypatch.setenv(f"{s.env_prefix}_SHOW_IMAGES", "true")
        monkeypatch.setenv(f"{s.env_prefix}_AUTH_HEADER", "")
    get_settings.cache_clear(); db.reset_engine(); cache.clear(); service.status.clear()
    db.init_db()
    with db.engine().begin() as c:
        c.execute(text("DELETE FROM articles"))
    real = httpx.Client
    monkeypatch.setattr(service.httpx, "Client", lambda **kw: real(**{"transport": httpx.MockTransport(handler), **kw}))
    yield
    db.reset_engine(); get_settings.cache_clear()


@pytest.fixture
def api():
    service.refresh_all()
    with TestClient(app) as c:
        yield c


def get(api, **params):
    r = api.get("/api/articles", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_all_four_sources_and_nothing_else(api):
    items = get(api)["items"]
    assert {i["source"] for i in items} == set(SOURCES)
    assert not any("bbc" in i["url"] for i in items)


def test_publisher_attribution(api):
    assert all(i["publisher"] == SOURCES[i["source"]].name for i in get(api)["items"])


def test_newest_first(api):
    ts = [i["published_ts"] for i in get(api)["items"]]
    assert ts == sorted(ts, reverse=True)


def test_language(api):
    assert get(api, language="ta")["total"] == 3
    assert [i["source"] for i in get(api, language="en")["items"]] == ["dtnext"]


@pytest.mark.parametrize("q,source", [("கனமழை", "dailythanthi"), ("சினிமா", "maalai_malar"),
    ("MARKETS", "dtnext"), ("கிரிக்", "thanthitv"), ("ma", "dtnext"), ("markets higher", "dtnext")])
def test_search(api, q, source):
    assert source in {i["source"] for i in get(api, q=q)["items"]}


@pytest.mark.parametrize("q", ["zzzznotthere", '"', "%", "_", "' OR 1=1 --"])
def test_search_no_match_or_hostile(api, q):
    assert get(api, q=q, source="thanthitv")["total"] == 0


def test_filters(api):
    assert get(api, source="dtnext")["total"] == 1
    assert get(api, category="cinema")["items"][0]["source"] == "maalai_malar"
    assert get(api, **{"from": "2001-01-01", "to": "2001-01-02"})["total"] == 0


def test_breaking_only_from_feed_data(api):
    assert [i["source"] for i in get(api, breaking=True)["items"]] == ["thanthitv"]


def test_pagination(api):
    a, b = get(api, page_size=3), get(api, page_size=3, page=2)
    assert (len(a["items"]), len(b["items"]), a["pages"]) == (3, 1, 2)
    assert not {i["id"] for i in a["items"]} & {i["id"] for i in b["items"]}


def test_duplicates_on_second_refresh(api):
    service.refresh_all(); cache.clear()
    assert get(api)["total"] == 4


def test_same_headline_different_url_deduped(api):
    row = normalize(RawArticle("Markets close higher", "https://www.dtnext.in/other"), SOURCES["dtnext"])
    assert db.upsert(row) is False


def test_tracking_params_removed(api):
    assert get(api, source="dtnext")["items"][0]["url"] == "https://www.dtnext.in/news/business/d"


def test_description_is_capped(api):
    assert len(get(api, source="dtnext")["items"][0]["description"]) <= 241


def test_insecure_image_dropped(api):
    assert get(api, source="thanthitv")["items"][0]["image_url"] is None


def test_images_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("DTNEXT_SHOW_IMAGES", "false")
    row = normalize(RawArticle("x", "https://www.dtnext.in/x", image_url="https://a.example.com/x.jpg"), SOURCES["dtnext"])
    assert row["image_url"] is None


@pytest.mark.parametrize("url", ["https://dtnext.in.evil.com/a", "https://evil.com/?u=dtnext.in",
    "javascript:alert(1)", "https://user@dtnext.in/a", "", "https://www.thehindu.com/a"])
def test_source_validation(url):
    assert normalize(RawArticle("t", url), SOURCES["dtnext"]) is None


def test_one_failure_does_not_stop_others(monkeypatch):
    def broken(client): raise SourceError("boom")
    monkeypatch.setattr(SOURCES["thanthitv"], "fetch", broken)
    out = service.refresh_all()["sources"]
    assert not out["thanthitv"]["ok"] and out["dtnext"]["ok"]


def test_robots_disallow_is_respected():
    t = httpx.MockTransport(lambda r: httpx.Response(200, text="User-agent: *\nDisallow: /"))
    with httpx.Client(transport=t) as c, pytest.raises(SourceError, match="disallows"):
        SOURCES["dtnext"].download(c, "https://www.dtnext.in/feed")


def test_403_is_reported_not_bypassed():
    calls = []
    def h(r):
        calls.append(r.url.path)
        return httpx.Response(404 if r.url.path == "/robots.txt" else 403)
    with httpx.Client(transport=httpx.MockTransport(h)) as c, pytest.raises(SourceError, match="refused"):
        SOURCES["dtnext"].download(c, "https://www.dtnext.in/feed")
    assert calls == ["/robots.txt", "/feed"]


def test_html_is_not_a_feed():
    with pytest.raises(SourceError, match="not an RSS"):
        SOURCES["dtnext"].parse(b"<html><body>homepage</body></html>")


def test_unconfigured_source_is_reported(api, monkeypatch):
    monkeypatch.setenv("THANTHITV_FEED_URLS", "")
    states = {s["key"]: s["state"] for s in api.get("/api/sources").json()}
    assert states["thanthitv"] == "not_configured" and states["dtnext"] == "connected"


def test_bad_params(api):
    for p in ({"source": "bbc"}, {"language": "fr"}, {"category": "nope"}, {"from": "2026-02-02", "to": "2026-01-01"}, {"page": 0}):
        assert api.get("/api/articles", params=p).status_code in (400, 422), p


def test_admin_requires_token(api):
    assert api.post("/api/admin/refresh").status_code == 401
    assert api.post("/api/admin/refresh", headers={"Authorization": "Bearer secret"}).status_code == 200
