"""image.so.com (360), 30 results per page via the sn offset."""

import time

import requests

from ..source_config import SO_ASYNC, SO_HEADERS
from ..text_utils import qdisp


def collect_360(queries, pages, cap):
    seen = {}
    for q in queries:
        for page in range(max(1, pages)):
            if len(seen) >= cap:
                break
            try:
                r = requests.get(SO_ASYNC, params={"q": q, "src": "srp", "sn": page * 30, "pn": 30},
                                 headers=SO_HEADERS, timeout=25)
            except requests.RequestException as e:
                print(f"[360] request failed: {e}")
                break
            if r.status_code != 200:
                print(f"[360] HTTP {r.status_code} for '{qdisp(q)}' page {page + 1}")
                break
            try:
                items = r.json().get("list") or []
            except ValueError:
                print(f"[360] non-JSON reply for '{qdisp(q)}' page {page + 1}")
                break
            before = len(seen)
            for item in items:
                u = item.get("img") or item.get("thumb") or ""
                if u.startswith("http"):
                    seen.setdefault(u, u)
            print(f"[360] '{qdisp(q)}' page {page + 1}: +{len(seen) - before}, {len(seen)} urls")
            if len(seen) == before:
                break
            time.sleep(1)
    return list(seen.items())
