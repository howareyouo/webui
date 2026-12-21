"""Build a face-cropped dataset for Textual Inversion from several image sources.

The primary search name is the positional `phrase`. `--queries` adds extra names
for the same person (e.g. Korean spelling on Naver, stage name), which is the
cheapest way to widen recall because most sources cap out at one page per query.

Sources (--source):
    auto      naver, daum, yahoojp, vnexpress, popbela, idntimes, wikimedia,
              yandex, 360, bing (default; no Getty)
    all       auto + getty (Getty is watermarked and 302s to VCG from this network)
    getty     Getty editorial search, direct then cdp
    direct    plain HTTP request to the Getty search page
    cdp       drive Chrome started with --remote-debugging-port=9222
    html      parse a Getty search page saved from the browser (Ctrl+S)
    naver     Naver image search, original press photos (fast, large)
    daum      Daum image search (Korean; press and blog photos, page=N paging)
    yahoojp   Yahoo Japan image search (16 originals per page, b offset)
    vnexpress VnExpress search (Vietnamese; ~4 originals per query, single page)
    popbela   Popbela search (Indonesian celebrity portal; ~20 originals per query)
    idntimes  IDN Times search (Indonesian; ~30 originals per query)
    yandex    Yandex images, origUrl field (30 originals per query, no usable paging)
    wikimedia Wikimedia Commons API (clean, but few photos per person)
    360       image.so.com (30 per page, sn offset, mixed quality)
    bing      Bing Images, which indexes Getty editorial files (watermarked, 612px)

Getty pages use &page=N (the gallery footer pagination); --pages controls how
many. 360 pages use sn = page * 30, Daum page=N, Yahoo Japan b = 1 + page * 20.
VnExpress, Popbela and IDN Times ignore page params, so pass more --queries
instead.

Faces smaller than --min-face, several faces, a yaw beyond --max-yaw degrees, or
crops softer than --min-sharp (Laplacian variance) are skipped, then
near-duplicates are dropped by average hash. Review `_review/contact_sheet.jpg`
before training.

Implementation lives in `dataset_builder/`; see AGENTS.md for the module map.
"""

from dataset_builder.build import main

if __name__ == "__main__":
    main()
