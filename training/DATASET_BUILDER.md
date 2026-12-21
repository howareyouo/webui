# Dataset builder

Scrapes images by person name from multiple image search sources and crops them to 512×512 face
images for Textual Inversion training; `check_identity.py` flags images whose face doesn't match
the set's centroid.

`build_dataset.py` and `check_identity.py` are the CLI entry points; implementation lives in
`dataset_builder/` (see Code layout below).

`phrase` is the primary search name; `--queries` appends other spellings of the same person
(Korean native name, stage name, English name variants).
Most sources return only one page per query, so **adding query terms is more effective than paging**.

## Building a dataset

```bash
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --queries "크리스탈 정,정수정" --count 120
```

Output: `001.jpg`, `002.jpg` … plus `_review/` (`contact_sheet.jpg` contact sheet,
`sources.csv` recording each image's source URL and source).
Existing images in `--out` are skipped, so it can be resumed repeatedly; re-run after expanding
`--queries` to top up. Images moved by `check_identity.py --quarantine` stay listed in `sources.csv`
and are skipped by URL on resume, so they aren't re-downloaded.

## Sources

`--source auto` (default) grabs in order naver → daum → yahoojp → vnexpress → popbela → idntimes →
wikimedia → yandex → theplace → 360 → bing, taking the union;
`--source all` additionally appends Getty; a single source can also be specified.

| Source | Per-query cap | Notes |
| --- | --- | --- |
| `naver` | ~60 unique originals | Korean news agency images, large and sharp; falls back to the `sc960_832` size on `search.pstatic.net` when the original fails |
| `daum` | ~80 original URLs per page | Korean news + blog images; `&page=N` works; the `oimgurl` field gives the original directly, strip `?type=w966` for the original |
| `yahoojp` | ~16 originals per page | Yahoo Japan image search; `&b=1+page*20` for paging. The 40 thumbnails on the page are `msp.c.yimg.jp` proxies (~200px); only take non-yimg originals from the `"url"` field |
| `vnexpress` | ~4 originals | VnExpress site search (Vietnam); ignores paging params; strip `?w=300&h=180…` for originals |
| `popbela` | ~20 originals | Indonesian fashion/celebrity portal; CMS images carry `?tr=w-…` scaling params, strip for originals; ignores paging |
| `idntimes` | ~30 originals | Indonesian IDN Times, same CMS as Popbela; ignores paging |
| `yandex` | 30 originals | Best quality tier, originals in `origUrl`; blocked after `p=1`, so scale only by varying query terms |
| `theplace` | ~38 originals per page | theplace-2.com celebrity gallery, sharp watermark-free originals; `/search/?q=` finds the person's gallery by English name, `?page=N` for paging; needs `Cookie: tp_js=1` to pass the JS challenge; non-English queries find nothing |
| `wikimedia` | single digits to 20 | Commons API, clean and watermark-free, but few solo photos |
| `360` | 30 per page | `sn=` paging works; quality varies (small images and watermarks are common) |
| `bing` | ~50 Getty assets | Returns Getty editorial images, watermarked, signature locked to 612px |
| `getty` | paging via `&page=N` | Best editorial quality, but non-subscriber images are watermarked; this machine's egress is geo-classified as China and 302 → VCG |
| `direct` / `cdp` / `html` | — | The three Getty image channels, for individual debugging |

Google Images and DuckDuckGo HTML have no directly parseable original URLs (pure JS rendering /
anti-bot challenges), so they aren't included.
Yandex and Naver paging params don't work from this machine (Naver's `&start=` returns the same batch,
Yandex's `p=1` returns an empty shell), so the script requests only the first page from these two and
scales via `--queries`.

Among non-Chinese/English sites, five sources — Korean/Japanese/Vietnamese/Indonesian — are verified
parseable; Seznam (Czech, JS-rendered results), Yahoo Japan's old domain `images.search.yahoo.co.jp`
(TLS failure), Mail.ru (302 login page), and sites such as Gala/Bunte (Germany), Purepeople/Gala
(France), El País/20minutos/Hola (Spain), Pudelek (Poland), Hürriyet (Turkey), Layalina (Arabic),
Sanook (Thailand) all return 403/404 or no relevant results and are not included.

## Common parameters

| Parameter | Description |
| --- | --- |
| `--source auto\|all\|getty\|naver\|daum\|yahoojp\|vnexpress\|popbela\|idntimes\|yandex\|theplace\|360\|wikimedia\|bing\|direct\|cdp\|html` | Image source, default `auto` |
| `--queries "a,b,c"` | Extra search names; Korean names help most on Naver/Daum |
| `--pages N` | Pages per query: Getty `&page=N`, theplace `?page=N`, 360 `sn=page*30`, Daum `page=N`, Yahoo Japan `b=1+page*20`, bing result pages (default 2) |
| `--terms a,b,c` | bing only: extra search terms appended after the primary name (default gettyimages, editorial, red carpet…) |
| `--count N` | Target count, default 100 (including images already in the dir) |
| `--min-src PX` | Minimum original edge, default 400, filters thumbnails and small images |
| `--min-sharp V` | Minimum post-crop Laplacian variance, default 6; `0` disables. Existing 36 images range 4.7–143, median ~12 |
| `--pad F` | Crop edge = face size × F, default 1.7 |
| `--min-face PX` | Minimum face edge, default 70 |
| `--max-yaw DEG` | Drop profiles beyond this angle, default 45; `0` disables |
| `--allow-multi-face` | Keep images with multiple large faces (dropped by default) |
| `--cdp URL` | With `--source cdp`, default `http://127.0.0.1:9222` |
| `--html PATH` | With `--source html`, parses a Getty search page saved via browser Ctrl+S |

Filter order: download → original size → face detection → face size/count → orientation → sharpness →
average-hash dedupe. Every skip in the log is tagged with its source, e.g. `[skip] yaw 52 deg [360] …`.

## Getty channel

When taking over the browser, the script needs a portable Chrome with a debug port (`F:\Program Files\Chrome`'s
Chrome++ wrapper swallows `--remote-debugging-port`, so use the extracted original):

```bash
# One-time setup (green extract, no registry writes)
mkdir -p tmp/chrome132 && cd tmp/chrome132
unzip -q "F:/Program Files/ChromePortable/GoogleChrome_132.0.6834.160.zip"
rm -f GoogleChrome/version.dll GoogleChrome/chrome++.ini
cd ../..

# Start
tmp/chrome132/GoogleChrome/chrome.exe --remote-debugging-port=9222 \
    --user-data-dir="G:\webui\tmp\cdpprof3" --no-first-run --window-position=-2400,-2400

# Scrape
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --source getty --pages 5
```

Local test: the egress IP is geo-classified as China by Getty, so the `.com` search page 302 →
`gettyimages.cn` → `vcg.com` (404 page), and the response has no editable country cookie. In this case
`direct` and `cdp` both get 0 assets, and the log prints `[cdp] page 1 at https://www.vcg.com/...`.
`--source all` puts Getty last, so a failure doesn't affect other sources.

For non-subscribers Getty only serves comps with "gettyimages / Credit: …" watermarks; the signed `s=` is
fixed at `612x612` or `1024x1024`, and manual edits are rejected by the CDN (400). So the default `auto`
doesn't include Getty; run `bing` or `getty` separately when editorial-style images are needed.

## Identity consistency check

```bash
venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung --quarantine
```

Uses InsightFace to score each image's similarity to the set centroid; below `--threshold` (default 0.30)
is flagged suspect; adding `--quarantine` moves them to `_review/suspects/` (A1111 only reads images in
the dataset root, ignoring subdirectories).

## Code layout

Both scripts are CLI entry points only; implementation is split by function in the `dataset_builder/` package:

| Module | Responsibility |
| --- | --- |
| `dataset_builder/source_config.py` | Headers, per-source URLs, parse regexes |
| `dataset_builder/text_utils.py` / `dataset_builder/download.py` | Console output, URL cleaning / image download |
| `dataset_builder/image_ops.py` / `dataset_builder/face_ops.py` | Crop, sharpness, hash, contact sheet / face detection and orientation |
| `dataset_builder/build.py` / `dataset_builder/identity_check.py` | Build main loop / identity check |
| `dataset_builder/sources/` | One module per source, `__init__.py` is the registry |

Before adding a source or changing constraints read `AGENTS.md` in this directory; for training after
building a dataset see `docs/training-guide.md`.
