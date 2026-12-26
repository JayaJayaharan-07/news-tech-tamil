"""Maalai Malar integration.

No current official RSS feed could be verified. Old directories list
/RSS/SectionRssFeed.aspx URLs from the previous website; do not assume they still work.
Verify with `python -m app.check_feeds <url>`, then set MAALAIMALAR_FEED_URLS.
"""
from .base import SourceAdapter


class MaalaiMalar(SourceAdapter):
    key = "maalai_malar"
    name = "Maalai Malar"
    language = "ta"
    homepage = "https://www.maalaimalar.com/"
    domains = ("maalaimalar.com",)
    env_prefix = "MAALAIMALAR"
