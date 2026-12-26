"""Daily Thanthi integration.

Candidate feed: https://www.dailythanthi.com/feed (reported as serving XML by a third-party
project; NOT verified live while this code was written). Run
`python -m app.check_feeds https://www.dailythanthi.com/feed` and, if it passes and the terms
suit your use, set DAILYTHANTHI_FEED_URLS.
"""
from .base import SourceAdapter


class DailyThanthi(SourceAdapter):
    key = "dailythanthi"
    name = "Daily Thanthi"
    language = "ta"
    homepage = "https://www.dailythanthi.com/"
    domains = ("dailythanthi.com",)
    env_prefix = "DAILYTHANTHI"
