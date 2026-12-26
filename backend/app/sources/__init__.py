"""The allowlist. Only adapters registered here can ever produce or serve articles."""
from .dailythanthi import DailyThanthi
from .dtnext import DTNext
from .maalai_malar import MaalaiMalar
from .thanthitv import ThanthiTV

SOURCES = {a.key: a for a in (DailyThanthi(), ThanthiTV(), MaalaiMalar(), DTNext())}
