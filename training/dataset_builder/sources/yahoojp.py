"""Yahoo Japan image search (16 originals per page, b offset)."""

import time
import urllib.parse

import requests

from ..source_config import YAHOO_JP_HEADERS, YAHOO_JP_SEARCH, YAHOO_ORIG_RE
from ..text_utils import clean_html, qdisp, strip_query, upgrade_wikimedia


def collect_yahoo_jp(queries, pages, cap):
    seen = {}
    for q in queries:
        for page in range(max(1, pages)):
            if len(seen) >= cap:
                break
            params = {"p": q}
            if page:
                params["b"] = 1 + page * 20
            try:
                r = requests.get(YAHOO_JP_SEARCH, params=params,
                                 headers=YAHOO_JP_HEADERS, timeout=25)
            except requests.RequestException as e:
                print(f"[yahoojp] request failed: {e}")
                break
            if r.status_code != 200:
                print(f"[yahoojp] HTTP {r.status_code} for '{qdisp(q)}' page {page + 1}")
                break
            text = clean_html(r.text)
            before = len(seen)
            for raw in YAHOO_ORIG_RE.findall(text):
                u = raw.replace("\\u0026", "&")
                if "yimg.jp" in urllib.parse.urlsplit(u).netloc:
                    continue
                u = strip_query(upgrade_wikimedia(u))
                if not u.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                seen.setdefault(u, u)
            print(f"[yahoojp] '{qdisp(q)}' page {page + 1}: +{len(seen) - before}, {len(seen)} urls")
            if len(seen) == before:
                break
            time.sleep(1)
    return list(seen.items())
