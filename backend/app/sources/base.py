"""Base adapter shared by the four publisher modules.

RSS/Atom works out of the box. If a publisher grants you a JSON API or a partner
feed instead, override `fetch()` in that publisher's module and return a list of
RawArticle. Everything downstream (validation, dedupe, storage, search) is unchanged.
"""
from __future__ import annotations

import calendar
import os
from dataclasses import dataclass, field
from urllib import robotparser
from urllib.parse import urlsplit

import feedparser
import httpx

from ..config import get_settings

MAX_FEED_BYTES = 5 * 1024 * 1024


class SourceError(Exception):
    pass


@dataclass
class RawArticle:
    title: str
    url: str
    description: str = ""
    image_url: str | None = None
    published_ts: int | None = None
    categories: list[str] = field(default_factory=list)


class SourceAdapter:
    key: str = ""
    name: str = ""
    language: str = ""          # "ta" or "en"
    homepage: str = ""
    domains: tuple[str, ...] = ()
    env_prefix: str = ""

    # ----- configuration (read from the environment, never hard-coded) -----
    @property
    def feed_urls(self) -> list[str]:
        raw = os.getenv(f"{self.env_prefix}_FEED_URLS", "")
        return [u.strip() for u in raw.split(",") if u.strip()]

    @property
    def show_images(self) -> bool:
        return os.getenv(f"{self.env_prefix}_SHOW_IMAGES", "true").lower() == "true"

    @property
    def configured(self) -> bool:
        return bool(self.feed_urls)

    def headers(self) -> dict[str, str]:
        h = {"User-Agent": get_settings().user_agent}
        auth = os.getenv(f"{self.env_prefix}_AUTH_HEADER", "")  # e.g. "X-Api-Key: abc"
        if ":" in auth:
            k, v = auth.split(":", 1)
            h[k.strip()] = v.strip()
        return h

    def owns_url(self, url: str) -> bool:
        try:
            p = urlsplit(url)
            host = (p.hostname or "").lower()
        except ValueError:
            return False
        if p.scheme not in ("http", "https") or p.username or p.password:
            return False
        return any(host == d or host.endswith("." + d) for d in self.domains)

    # ----- fetching -----
    def check_robots(self, client: httpx.Client, url: str) -> None:
        p = urlsplit(url)
        r = client.get(f"{p.scheme}://{p.netloc}/robots.txt",
                       headers={"User-Agent": get_settings().user_agent})
        if r.status_code >= 500:
            raise SourceError(f"robots.txt returned {r.status_code}; skipping this run")
        if r.status_code != 200:
            return
        rp = robotparser.RobotFileParser()
        rp.parse(r.text.splitlines())
        if not rp.can_fetch(get_settings().user_agent, url):
            raise SourceError(f"robots.txt disallows {url}")

    def download(self, client: httpx.Client, url: str) -> bytes:
        self.check_robots(client, url)
        with client.stream("GET", url, headers=self.headers()) as r:
            if r.status_code in (401, 403, 429, 451):
                raise SourceError(
                    f"Publisher refused access (HTTP {r.status_code}). Not retrying by other "
                    "means; request an authorized feed from the publisher."
                )
            if r.status_code != 200:
                raise SourceError(f"HTTP {r.status_code} from {url}")
            body = bytearray()
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > MAX_FEED_BYTES:
                    raise SourceError("Feed is larger than 5 MB")
            return bytes(body)

    def parse(self, data: bytes) -> list[RawArticle]:
        feed = feedparser.parse(data)
        if not feed.get("version"):
            raise SourceError("Response is not an RSS or Atom feed")
        out = []
        for e in feed.entries:
            when = e.get("published_parsed") or e.get("updated_parsed")
            out.append(RawArticle(
                title=e.get("title", ""),
                url=e.get("link", ""),
                description=e.get("summary", ""),
                image_url=_entry_image(e),
                published_ts=calendar.timegm(when) if when else None,
                categories=[t.get("term") for t in e.get("tags", []) if t.get("term")],
            ))
        return out

    def fetch(self, client: httpx.Client) -> list[RawArticle]:
        items, errors = [], []
        for url in self.feed_urls:
            try:
                items += self.parse(self.download(client, url))
            except (SourceError, httpx.HTTPError) as exc:
                errors.append(f"{url}: {exc}")
        if errors and not items:
            raise SourceError("; ".join(errors))
        return items


def _entry_image(e) -> str | None:
    for m in e.get("media_content", []):
        t = m.get("type", "") or m.get("medium", "")
        if m.get("url") and (not t or "image" in t):
            return m["url"]
    for m in e.get("media_thumbnail", []):
        if m.get("url"):
            return m["url"]
    for link in e.get("links", []):
        if link.get("rel") == "enclosure" and link.get("type", "").startswith("image/"):
            return link.get("href")
    import re
    html = e.get("summary", "") + "".join(c.get("value", "") for c in e.get("content", []))
    m = re.search(r"""<img[^>]+src=["']([^"']+)""", html, re.I)
    return m.group(1) if m else None
