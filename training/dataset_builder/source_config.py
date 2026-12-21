"""Shared constants: hosts, request headers, URL templates and regexes.

Add a new source by putting its URL/headers/pattern here, then writing a
collector in ``dataset_builder/sources``.
"""

import re

GETTY_HOST = "https://www.gettyimages.com"
SEARCH_PATH = "/search/2/image"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)
HEADERS = {"User-Agent": UA, "Referer": GETTY_HOST + "/", "Accept-Language": "en-US,en;q=0.9"}
NAVER_HEADERS = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9",
                 "Referer": "https://search.naver.com/"}
YANDEX_HEADERS = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                  "Referer": "https://yandex.com/images/"}
SO_HEADERS = {"User-Agent": UA, "Referer": "https://image.so.com/"}
WIKI_HEADERS = {"User-Agent": "celebrity-dataset/1.0 (local tool)"}
DAUM_HEADERS = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9",
                "Referer": "https://search.daum.net/"}
YAHOO_JP_HEADERS = {"User-Agent": UA, "Accept-Language": "ja-JP,ja;q=0.9",
                    "Referer": "https://search.yahoo.co.jp/"}
VNEXPRESS_HEADERS = {"User-Agent": UA, "Accept-Language": "vi-VN,vi;q=0.9",
                     "Referer": "https://timkiem.vnexpress.net/"}
POPBELA_HEADERS = {"User-Agent": UA, "Accept-Language": "id-ID,id;q=0.9",
                   "Referer": "https://www.popbela.com/"}
IDNTIMES_HEADERS = {"User-Agent": UA, "Accept-Language": "id-ID,id;q=0.9",
                    "Referer": "https://www.idntimes.com/"}
THEPLACE_HOST = "https://theplace-2.com"
# theplace-2.com gates HTML behind a JS cookie challenge (403 without tp_js=1).
THEPLACE_HEADERS = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                    "Referer": THEPLACE_HOST + "/", "Cookie": "tp_js=1"}

SOURCE_HEADERS = {
    "naver": NAVER_HEADERS,
    "yandex": YANDEX_HEADERS,
    "360": SO_HEADERS,
    "wikimedia": WIKI_HEADERS,
    "bing": HEADERS,
    "getty": HEADERS,
    "daum": DAUM_HEADERS,
    "yahoojp": YAHOO_JP_HEADERS,
    "vnexpress": VNEXPRESS_HEADERS,
    "popbela": POPBELA_HEADERS,
    "idntimes": IDNTIMES_HEADERS,
    "theplace": THEPLACE_HEADERS,
}

NAVER_SEARCH = "https://search.naver.com/search.naver"
NAVER_PROXY = "https://search.pstatic.net/common/?src={src}&type=sc960_832"
YANDEX_SEARCH = "https://yandex.com/images/search"
SO_ASYNC = "https://image.so.com/j"
WIKI_API = "https://commons.wikimedia.org/w/api.php"
BING_ASYNC = "https://www.bing.com/images/async?q={q}&first={first}&count=35&mmasync=1"
DAUM_SEARCH = "https://search.daum.net/search"
YAHOO_JP_SEARCH = "https://search.yahoo.co.jp/image/search"
VNEXPRESS_SEARCH = "https://timkiem.vnexpress.net/"
POPBELA_SEARCH = "https://www.popbela.com/search"
IDNTIMES_SEARCH = "https://www.idntimes.com/search"
THEPLACE_SEARCH = THEPLACE_HOST + "/search/"
THEPLACE_GALLERY = THEPLACE_HOST + "/photos"
DEFAULT_TERMS = ("gettyimages", "getty", "editorial", "red carpet", "premiere",
                 "fashion show", "event", "actress", "portrait", "photos")

CDN_RE = re.compile(r"https?://media\.gettyimages\.com/id/(\d+)/[a-z-]+/[^\"'\\\s]+", re.IGNORECASE)
SIZE_RE = re.compile(r"[?&]s=(\d+)x(\d+)")
C_RE = re.compile(r"[?&]c=")
NAVER_RE = re.compile(r"https?://search\.pstatic\.net/[^\"'<>\s]+", re.IGNORECASE)
YANDEX_RE = re.compile(r'"origUrl":"(https?://[^"]+)"')
WIKI_THUMB_RE = re.compile(
    r"^(https?://upload\.wikimedia\.org/wikipedia/commons)/thumb/(.+?)/\d+px-[^/]+$")
DAUM_RE = re.compile(r'oimgurl:\s*"([^"]+)"')
DAUM_NOISE_RE = re.compile(r"daumcdn\.net/search/statics|/favicon|logo|sprite|/static/",
                           re.IGNORECASE)
YAHOO_ORIG_RE = re.compile(r'"url":"(https?://[^"]+)"')
VNEXPRESS_RE = re.compile(
    r"https?://i1-[a-z0-9.-]+\.vnecdn\.net/[^\"'\s<>]+?\.(?:jpe?g|png)", re.IGNORECASE)
POPBELA_RE = re.compile(
    r"https?://image\.popbela\.com/post/[^\"'\s<>?]+?\.(?:jpe?g|png|webp)", re.IGNORECASE)
IDNTIMES_RE = re.compile(
    r"https?://image\.idntimes\.com/post/[^\"'\s<>?]+?\.(?:jpe?g|png|webp)", re.IGNORECASE)
PAGE_LINK_RE = re.compile(r"gallery-footer-pagination.*?</(?:nav|div)>", re.DOTALL)
# Gallery/search item: link to the pic page followed by its 400px cached thumbnail.
THEPLACE_ITEM_RE = re.compile(
    r'href="/photos/([^"/]+)/pic-(\d+)\.html">\s*<img src="(/cache/storage/[^"]+)"')
# Thumbnail suffix that sits before the extension; originals live under /storage/.
THEPLACE_THUMB_SUFFIX_RE = re.compile(r"-gthumb-gpdatah\d+(?=\.\w+$)")
BS = chr(92)
