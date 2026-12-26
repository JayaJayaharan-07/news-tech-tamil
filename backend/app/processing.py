"""Turns raw feed items from any publisher into one normalized, validated shape."""
import hashlib
import html
import ipaddress
import re
import time
import unicodedata
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

from .sources.base import RawArticle, SourceAdapter

MAX_DESCRIPTION = 240
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|ref)$", re.I)

CATEGORIES: dict[str, tuple[str, ...]] = {
    "politics": ("politic", "election", "அரசியல்", "தேர்தல்"),
    "cinema": ("cinema", "entertainment", "movie", "ott", "சினிமா", "திரை"),
    "sports": ("sport", "cricket", "football", "விளையாட்டு", "கிரிக்கெட்"),
    "business": ("business", "economy", "market", "வணிகம்", "வர்த்தகம்"),
    "technology": ("technology", "tech", "gadget", "தொழில்நுட்பம்"),
    "tamilnadu": ("tamilnadu", "tamil-nadu", "tamil nadu", "chennai", "districts", "தமிழ்நாடு", "தமிழகம்", "சென்னை", "மாவட்ட"),
    "india": ("india", "national", "இந்தியா", "தேசிய"),
    "world": ("world", "international", "உலகம்"),
}
BREAKING = ("breaking", "பிரேக்கிங்")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def clean_text(value: str) -> str:
    value = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", value or "")
    value = html.unescape(re.sub(r"<[^>]+>", " ", value))
    return nfc(" ".join(value.split()))


def excerpt(value: str) -> str:
    text = clean_text(value)
    if len(text) <= MAX_DESCRIPTION:
        return text
    cut = text[:MAX_DESCRIPTION].rsplit(" ", 1)[0]
    return cut.rstrip(" ,.;:") + "…"


def canonical_url(url: str) -> str:
    p = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)])
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path, query, ""))


def valid_image(url: str | None) -> str | None:
    if not url:
        return None
    try:
        p = urlsplit(url.strip())
        host = p.hostname or ""
    except ValueError:
        return None
    if p.scheme != "https" or p.username or p.password or "." not in host or host.endswith(".local"):
        return None
    try:
        ipaddress.ip_address(host)
        return None  # raw IP addresses are never a publisher CDN
    except ValueError:
        return url.strip()


def categorize(url: str, tags: list[str]) -> str:
    path = unquote(urlsplit(url).path).lower()
    sections = " ".join(path.strip("/").split("/")[:-1])
    for hay in (nfc(" ".join(tags)).lower(), sections):
        for name, needles in CATEGORIES.items():
            for n in needles:
                if n.isascii():
                    if re.search(rf"(?<![a-z]){re.escape(n)}", hay):
                        return name
                elif nfc(n) in hay:
                    return name
    return "other"


def normalize(raw: RawArticle, src: SourceAdapter, now: int | None = None) -> dict | None:
    """Returns a row ready for the database, or None if the item must be rejected."""
    now = now or int(time.time())
    title = clean_text(raw.title)
    if not title or not src.owns_url(raw.url):
        return None
    url = canonical_url(raw.url)
    description = excerpt(raw.description)
    category = categorize(url, raw.categories)
    ts = raw.published_ts
    if ts is not None and not (0 < ts <= now + 3600):
        ts = None
    label = " ".join(raw.categories).lower()
    return {
        "source": src.key,
        "language": src.language,
        "title": title,
        "description": description,
        "url": url,
        "image_url": valid_image(raw.image_url) if src.show_images else None,
        "category": category,
        "is_breaking": any(b in label for b in BREAKING),
        "published_ts": ts,
        "sort_ts": ts or now,
        "fetched_ts": now,
        "title_hash": hashlib.sha256(f"{src.key}|{title.casefold()}".encode()).hexdigest(),
        "search_text": nfc(" ".join([title, description, src.name, category, *raw.categories])).casefold(),
    }
