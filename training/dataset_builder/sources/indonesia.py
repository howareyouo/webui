"""Indonesian celebrity portals: Popbela and IDN Times.

Both run the same CMS, so the asset path and the query-strip trick are shared.
"""

import time

import requests

from ..source_config import (IDNTIMES_HEADERS, IDNTIMES_RE, IDNTIMES_SEARCH,
                      POPBELA_HEADERS, POPBELA_RE, POPBELA_SEARCH)
from ..text_utils import clean_html, qdisp, strip_query


def collect_portal(name, search_url, headers, pattern, queries, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        try:
            r = requests.get(search_url, params={"q": q}, headers=headers, timeout=25)
        except requests.RequestException as e:
            print(f"[{name}] request failed: {e}")
            continue
        if r.status_code != 200:
            print(f"[{name}] HTTP {r.status_code} for '{qdisp(q)}'")
            continue
        text = clean_html(r.text)
        before = len(seen)
        for raw in pattern.findall(text):
            u = strip_query(raw)
            seen.setdefault(u, u)
        print(f"[{name}] '{qdisp(q)}': +{len(seen) - before}, {len(seen)} urls")
        time.sleep(1)
    return list(seen.items())


def collect_popbela(queries, cap):
    return collect_portal("popbela", POPBELA_SEARCH, POPBELA_HEADERS, POPBELA_RE, queries, cap)


def collect_idntimes(queries, cap):
    return collect_portal("idntimes", IDNTIMES_SEARCH, IDNTIMES_HEADERS, IDNTIMES_RE, queries, cap)
