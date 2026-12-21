"""VnExpress site search (Vietnamese; few originals, no paging)."""

import time

import requests

from ..source_config import VNEXPRESS_HEADERS, VNEXPRESS_RE, VNEXPRESS_SEARCH
from ..text_utils import clean_html, qdisp, strip_query


def collect_vnexpress(queries, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        try:
            r = requests.get(VNEXPRESS_SEARCH, params={"q": q},
                             headers=VNEXPRESS_HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"[vnexpress] request failed: {e}")
            continue
        if r.status_code != 200:
            print(f"[vnexpress] HTTP {r.status_code} for '{qdisp(q)}'")
            continue
        text = clean_html(r.text)
        before = len(seen)
        for raw in VNEXPRESS_RE.findall(text):
            u = strip_query(raw)
            seen.setdefault(u, u)
        print(f"[vnexpress] '{qdisp(q)}': +{len(seen) - before}, {len(seen)} urls")
        time.sleep(1)
    return list(seen.items())
