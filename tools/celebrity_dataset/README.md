# celebrity_dataset

从多个图片搜索源按人名抓图，裁成 512×512 人脸图，用于 Textual Inversion 训练。

`phrase` 是主搜索名；`--queries` 可以追加同一个人的其他写法（韩文本名、艺名、英文名混写）。
多数源每条查询只给一页结果，所以**加查询词比翻页更有效**。

## 建集

```bash
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out train/krystal_jung --queries "크리스탈 정,정수정" --count 120
```

输出：`001.jpg`、`002.jpg` … 加 `_review/`（`contact_sheet.jpg` 拼图、`sources.csv` 记录每张图的源 URL 和来源）。
`--out` 里已有的图会被跳过，可以反复续跑；`--queries` 扩量后重跑即可补图。
被 `check_identity.py --quarantine` 移走的图会留在 `sources.csv` 里，续跑时按 URL 跳过，不会重新下载。

## 来源

`--source auto`（默认）依次抓 naver → daum → yahoojp → vnexpress → popbela → idntimes →
wikimedia → yandex → 360 → bing，取并集；
`--source all` 再追加 Getty；也可以只指定单个源。

| 源 | 每查询上限 | 特点 |
| --- | --- | --- |
| `naver` | 约 60 个唯一原图 | 韩国新闻社图，尺寸大、清晰；直连原图失败时自动回退到 `search.pstatic.net` 的 `sc960_832` 缩放档 |
| `daum` | 每页约 80 个原图 URL | 韩国新闻图 + 博客图；`&page=N` 有效，`oimgurl` 字段直接给原图，去掉 `?type=w966` 即原图 |
| `yahoojp` | 每页约 16 张原图 | 日本 Yahoo 图像搜索；`&b=1+page*20` 翻页。页面里 40 个缩略图是 `msp.c.yimg.jp` 代理（约 200px），只取 `"url"` 字段里非 yimg 的原图 |
| `vnexpress` | 约 4 张原图 | 越南 VnExpress 站内搜索；忽略分页参数，去掉 `?w=300&h=180…` 即原图 |
| `popbela` | 约 20 张原图 | 印尼时尚/明星门户；CMS 图片带 `?tr=w-…` 缩放参数，去掉即原图；忽略分页 |
| `idntimes` | 约 30 张原图 | 印尼 IDN Times，与 Popbela 同一套 CMS；忽略分页 |
| `yandex` | 30 张原图 | 质量最好的一档，`origUrl` 里有原图地址；`p=1` 之后被挡，只能靠换查询词扩量 |
| `wikimedia` | 个位数～20 | Commons API，干净无水印，但单人照片很少 |
| `360` | 每页 30 张 | `sn=` 翻页有效，质量参差（小图、水印常见） |
| `bing` | 约 50 个 Getty asset | 召回的是 Getty 编辑图，带水印、签名锁 612px |
| `getty` | 按 `&page=N` 翻页 | 编辑图质量最高，但非订阅图带水印；本机出口被判定为中国区会 302 → VCG |
| `direct` / `cdp` / `html` | — | Getty 的三条取图通道，单独调试时用 |

Google 图片和 DuckDuckGo 的 HTML 里没有可直接解析的原图地址（纯 JS 渲染 / 反爬挑战），没有纳入。
Yandex 和 Naver 的翻页参数在本机实测无效（Naver 的 `&start=` 返回同一批结果，Yandex 的 `p=1` 返回空壳），
所以脚本对这两个源只请求第一页，靠 `--queries` 扩量。

非中英文站点里，韩/日/越/印尼五个源实测可解析；Seznam（捷克，结果由 JS 渲染）、
Yahoo Japan 的旧域名 `images.search.yahoo.co.jp`（TLS 失败）、Mail.ru（302 登录页），
以及德国 Gala/Bunte、法国 Purepeople/Gala、西班牙 El País/20minutos/Hola、波兰 Pudelek、
土耳其 Hürriyet、阿拉伯 Layalina、泰国 Sanook 等站点均返回 403/404 或无相关结果，未纳入。

## 常用参数

| 参数 | 说明 |
| --- | --- |
| `--source auto\|all\|getty\|naver\|daum\|yahoojp\|vnexpress\|popbela\|idntimes\|yandex\|360\|wikimedia\|bing\|direct\|cdp\|html` | 取图来源，默认 `auto` |
| `--queries "a,b,c"` | 追加搜索名；韩文名对 Naver/Daum 效果最明显 |
| `--pages N` | 每个查询翻几页：Getty `&page=N`、360 `sn=page*30`、Daum `page=N`、Yahoo Japan `b=1+page*20`、bing 结果页（默认 2） |
| `--terms a,b,c` | 仅 bing：在主名后追加的搜索词（默认 gettyimages、editorial、red carpet…） |
| `--count N` | 目标张数，默认 100（含目录里已有的图） |
| `--min-src PX` | 原图最小边，默认 400，过滤缩略图和小图 |
| `--min-sharp V` | 裁剪后 Laplacian 方差下限，默认 6；`0` 关闭。现有 36 张分布在 4.7–143，中位数约 12 |
| `--pad F` | 裁剪边长 = 人脸尺寸 × F，默认 1.7 |
| `--min-face PX` | 人脸最小边，默认 70 |
| `--max-yaw DEG` | 侧脸超过这个角度丢弃，默认 45；`0` 关闭 |
| `--allow-multi-face` | 保留有多个大脸的图（默认丢） |
| `--cdp URL` | 配合 `--source cdp`，默认 `http://127.0.0.1:9222` |
| `--html PATH` | 配合 `--source html`，解析浏览器 Ctrl+S 保存的 Getty 搜索页 |

过滤顺序：下载 → 原图尺寸 → 人脸检测 → 人脸大小/数量 → 朝向 → 清晰度 → 平均哈希去重。
日志里每条跳过都会标出来源，例如 `[skip] yaw 52 deg [360] …`。

## Getty 通道

脚本接管浏览器时需要带调试端口的 portable Chrome（`F:\Program Files\Chrome` 的 Chrome++ 包装器会吞掉
`--remote-debugging-port`，所以用解压出来的原版）：

```bash
# 一次性准备（绿色解压，不写注册表）
mkdir -p tmp/chrome132 && cd tmp/chrome132
unzip -q "F:/Program Files/ChromePortable/GoogleChrome_132.0.6834.160.zip"
rm -f GoogleChrome/version.dll GoogleChrome/chrome++.ini
cd ../..

# 启动
tmp/chrome132/GoogleChrome/chrome.exe --remote-debugging-port=9222 \
    --user-data-dir="G:\webui\tmp\cdpprof3" --no-first-run --window-position=-2400,-2400

# 抓取
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out train/krystal_jung --source getty --pages 5
```

本机实测：出口 IP 会被 Getty 判到中国区，`.com` 的搜索页 302 → `gettyimages.cn` → `vcg.com`（404 页），
响应里没有可改的国家 cookie。这种情况下 `direct` 和 `cdp` 都只能拿到 0 个 asset，日志里会打出
`[cdp] page 1 at https://www.vcg.com/...`。`--source all` 会把 Getty 放在最后，失败不影响其他源。

Getty 对非订阅用户只给带 "gettyimages / Credit: …" 水印的 comp 图，签名的 `s=` 固定在 `612x612` 或
`1024x1024`，手改会被 CDN 拒绝（400）。所以默认的 `auto` 不含 Getty；需要编辑图质感的图时再单独跑 `bing` 或 `getty`。

## 查身份一致性

```bash
venv/Scripts/python.exe tools/celebrity_dataset/check_identity.py train/krystal_jung --quarantine
```

用 InsightFace 算每张图与集合中心的相似度，低于 `--threshold`（默认 0.30）的标为可疑；加 `--quarantine`
会移到 `_review/suspects/`（A1111 只读数据集根目录的图，忽略子目录）。

## 代码结构

两个脚本只是 CLI 入口，实现按功能拆在 `cds/` 包里：

| 模块 | 职责 |
| --- | --- |
| `cds/config.py` | 请求头、各源 URL、解图正则 |
| `cds/util.py` / `cds/net.py` | 控制台输出、URL 清理 / 图片下载 |
| `cds/imaging.py` / `cds/faces.py` | 裁剪、清晰度、哈希、拼图 / 人脸检测与朝向 |
| `cds/build.py` / `cds/identity.py` | 建集主循环 / 身份检查 |
| `cds/sources/` | 每个来源一个模块，`__init__.py` 是注册表 |

加来源、改约束前先看同目录的 `AGENTS.md`；建集之后的训练流程见 `docs/embedding-training.md`。