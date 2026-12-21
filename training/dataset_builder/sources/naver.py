"""Naver image search (Korean press photos, large originals)."""

import time
import urllib.parse

import requests

from ..source_config import BS, NAVER_HEADERS, NAVER_PROXY, NAVER_RE, NAVER_SEARCH
from ..text_utils import qdisp


def naver_original_urls(text):
    """Naver wraps each result in search.pstatic.net/common/?src=<url>; pull the source out."""
    found = {}
    for raw in NAVER_RE.findall(text):
        src = (urllib.parse.parse_qs(urllib.parse.urlsplit(raw).query).get("src") or [""])[0]
        src = src.replace("\\/", "/")
        cut = src.find(BS)
        if cut < 0:
            cut = src.find("&type=")
        if cut > 0:
            src = src[:cut]
        if src.startswith("http"):
            found.setdefault(src, src)
    return list(found)


def naver_proxy_url(url):
    return NAVER_PROXY.format(src=urllib.parse.quote(url, safe=""))


def collect_naver(queries, cap):
    seen = {}
    for q in queries:
        if len(seen) >= cap:
            break
        try:
            r = requests.get(NAVER_SEARCH, params={"where": "image", "query": q},
                             headers=NAVER_HEADERS, timeout=25)
        except requests.RequestException as e:
            print(f"[naver] request failed: {e}")
            continue
        if r.status_code != 200:
            print(f"[naver] HTTP {r.status_code} for '{qdisp(q)}'")
            continue
        before = len(seen)
        for u in naver_original_urls(r.text):
            seen.setdefault(u, u)
        print(f"[naver] '{qdisp(q)}': +{len(seen) - before}, {len(seen)} urls")
        time.sleep(1)
    return list(seen.items())
