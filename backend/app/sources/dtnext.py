"""DT Next integration.

No official RSS feed or public API could be verified. DT Next's terms of use prohibit
redistributing or publicly displaying its Publications without a licence, so get written
permission before a public launch. Then set DTNEXT_FEED_URLS.
"""
from .base import SourceAdapter


class DTNext(SourceAdapter):
    key = "dtnext"
    name = "DT Next"
    language = "en"
    homepage = "https://www.dtnext.in/"
    domains = ("dtnext.in",)
    env_prefix = "DTNEXT"
