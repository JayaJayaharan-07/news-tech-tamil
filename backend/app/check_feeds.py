"""Check whether a URL is a usable feed for this app.

    python -m app.check_feeds https://www.dailythanthi.com/feed
"""
import sys

import httpx

from .processing import normalize
from .sources import SOURCES


def check(url: str) -> bool:
    src = next((s for s in SOURCES.values() if s.owns_url(url)), None)
    print(f"\n{url}")
    if not src:
        print("  FAIL  not on one of the four approved domains")
        return False
    try:
        with httpx.Client(timeout=15, follow_redirects=True) as c:
            raw = src.parse(src.download(c, url))
    except Exception as exc:
        print(f"  FAIL  {exc}")
        return False
    rows = [r for r in (normalize(x, src) for x in raw) if r]
    if not rows:
        print(f"  FAIL  feed parsed, but none of its {len(raw)} items link to {src.domains[0]}")
        return False
    print(f"  OK    {src.name}: {len(rows)} usable articles, "
          f"{sum(1 for r in rows if r['image_url'])} with images, "
          f"{sum(1 for r in rows if r['published_ts'])} with dates")
    for r in rows[:3]:
        print(f"        - {r['title']}\n          {r['url']}")
    print(f"  Add to .env:  {src.env_prefix}_FEED_URLS={url}")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [check(u) for u in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
