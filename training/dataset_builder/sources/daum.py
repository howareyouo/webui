"""Daum image search (Korean press and blog photos, page=N paging)."""

import time

import requests

from ..source_config import DAUM_HEADERS, DAUM_NOISE_RE, DAUM_RE, DAUM_SEARCH
from ..text_utils import clean_html, qdisp, strip_query


def collect_daum(queries, pages, cap):
    seen = {}
    for q in queries:
        for page in range(1, max(1, pages) + 1):
            if len(seen) >= cap:
                break
            try:
                r = requests.get(DAUM_SEARCH, params={"w": "img", "q": q, "page": page},
                                 headers=DAUM_HEADERS, timeout=25)
            except requests.RequestException as e:
                print(f"[daum] request failed: {e}")
                break
            if r.status_code != 200:
                print(f"[daum] HTTP {r.status_code} for '{qdisp(q)}' page {page}")
                break
            text = clean_html(r.text)
            before = len(seen)
            for raw in DAUM_RE.findall(text):
                u = strip_query(raw)
                if not u.startswith("http") or DAUM_NOISE_RE.search(u):
                    continue
                seen.setdefault(u, u)
            print(f"[daum] '{qdisp(q)}' page {page}: +{len(seen) - before}, {len(seen)} urls")
            if len(seen) == before:
                break
            time.sleep(1)
    return list(seen.items())
