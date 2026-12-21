"""One module per image source, plus the source registry.

Every collector returns a list of ``(asset_id, url)`` pairs. Getty has three
extra channels (direct/cdp/html) that need argparse state, so it is dispatched
from ``dataset_builder.build`` instead of ``dispatch()`` below.

Adding a source: constants in ``dataset_builder/source_config.py``, a module here returning the
same pair list, register it in ``dispatch()``, add the name to ``AGGREGATORS``
and to the ``--source`` choices in ``build_dataset.py``, then document it.
"""

from .bing import collect_bing
from .daum import collect_daum
from .img360 import collect_360
from .indonesia import collect_idntimes, collect_popbela
from .naver import collect_naver
from .theplace import collect_theplace
from .vnexpress import collect_vnexpress
from .wikimedia import collect_wikimedia
from .yahoojp import collect_yahoo_jp
from .yandex import collect_yandex

AGGREGATORS = ["naver", "daum", "yahoojp", "vnexpress", "popbela", "idntimes",
               "wikimedia", "yandex", "theplace", "360", "bing"]
ALL_SOURCES = AGGREGATORS + ["getty"]


def dispatch(name, phrase, queries, pages, cap, terms):
    """Run one search backend. Getty's channels are handled in ``dataset_builder.build``."""
    if name == "bing":
        return collect_bing(phrase, pages, cap, terms)
    if name == "naver":
        return collect_naver(queries, cap)
    if name == "yandex":
        return collect_yandex(queries, cap)
    if name == "theplace":
        return collect_theplace(queries, pages, cap)
    if name == "360":
        return collect_360(queries, pages, cap)
    if name == "wikimedia":
        return collect_wikimedia(queries, cap)
    if name == "daum":
        return collect_daum(queries, pages, cap)
    if name == "yahoojp":
        return collect_yahoo_jp(queries, pages, cap)
    if name == "vnexpress":
        return collect_vnexpress(queries, cap)
    if name == "popbela":
        return collect_popbela(queries, cap)
    if name == "idntimes":
        return collect_idntimes(queries, cap)
    raise SystemExit(f"unknown source {name}")
