"""Thanthi TV integration.

No official RSS feed or public API could be verified. Ask the publisher for an authorized
feed, then set THANTHITV_FEED_URLS (or override fetch() for a JSON API).
"""
from .base import SourceAdapter


class ThanthiTV(SourceAdapter):
    key = "thanthitv"
    name = "Thanthi TV"
    language = "ta"
    homepage = "https://www.thanthitv.com/"
    domains = ("thanthitv.com",)
    env_prefix = "THANTHITV"
