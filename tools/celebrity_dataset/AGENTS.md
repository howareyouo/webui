# celebrity_dataset 开发说明

从多个图片搜索源按人名抓图，裁成 512×512 人脸图，供 Textual Inversion 训练；
`check_identity.py` 用 InsightFace 找出与集合中心不像的图。

两个脚本只是 CLI 入口，全部逻辑在 `cds/` 包里。

## 目录结构

| 路径 | 职责 |
| --- | --- |
| `build_dataset.py` | 建集入口：argparse 在 `cds/build.py`，这里只有 docstring |
| `check_identity.py` | 查身份入口，argparse 在 `cds/identity.py` |
| `cds/config.py` | 全部常量：请求头、各源 URL、正则、`DEFAULT_TERMS` |
| `cds/util.py` | `qdisp`（控制台安全输出）、`clean_html`、`upgrade_wikimedia`、`strip_query` |
| `cds/net.py` | `fetch_image`：下载 + 尺寸/比例/格式过滤 |
| `cds/imaging.py` | 清晰度、方形裁剪、平均哈希、汉明距离、拼图 |
| `cds/faces.py` | mediapipe 人脸检测、InsightFace 朝向/多脸检查 |
| `cds/build.py` | 候选汇总、下载→过滤→保存主循环、断点续跑 |
| `cds/identity.py` | medoid 相似度、可疑名单、隔离 |
| `cds/sources/__init__.py` | `AGGREGATORS`/`ALL_SOURCES` 注册表与 `dispatch()` |
| `cds/sources/<name>.py` | 每个来源一个模块，统一返回 `[(asset_id, url)]` |
| `docs/embedding-training.md` | 建集之后的 TI 训练手册：已验证默认配方（24 张精选图、4 向量、150 步、lr 0.004、`subject.txt`、原生 `v1-5-pruned-emaonly`；成品 `krystal_jung_v15` 实测优于 darkphoenix 版 `krystal_jung_mv4`）、celebrity 批画像与高赞参考档案、其它高评价路线（8 向量/长训/LoRA）、krystal 单向量基线、底模选择与原生 base 对比实测、训练加速与 UI 占用检查（默认 xformers/SDP/channels_last + torch.compile UNet，11.4→3.4 s/step）、`tools/train_embedding.py` 用法、踩坑与验收 |
| `docs/celebrity-training-methods.md` | 从 `models/embeddings/celebrity/` 存档提炼的高评价训练方式独立参考：JG 短训、短训高向量、4000 步 10 向量组、Subject 精修、长训单人配方、SoloTI 大向量、高下载极端范数警示，含可复用命令、参数映射与完整档案表 |

`indonesia.py` 同时实现 Popbela 和 IDN Times，两者是同一套 CMS。

## 运行

```bash
# 建集（auto 源，含韩/日/越/印尼/维基/Yandex/360/bing）
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out train/krystal_jung --queries "크리스탈 정,정수정" --count 120

# 续跑同一目录即可补图；加 --source 单源排查
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out train/krystal_jung --source daum --count 10

# 身份一致性检查，可选隔离
venv/Scripts/python.exe tools/celebrity_dataset/check_identity.py train/krystal_jung --quarantine
```

## 新增一个来源

1. `cds/config.py` 加 URL、请求头（并进 `SOURCE_HEADERS`）、解析正则。
2. `cds/sources/` 加模块，函数返回 `[(asset_id, url)]`；asset_id 用于日志和去重，
   同一资产在不同页必须稳定。
3. `cds/sources/__init__.py` 在 `dispatch()` 注册，并按定位加入 `AGGREGATORS`
   （`auto` 会跑；`ALL_SOURCES` 自动包含）。
4. `cds/build.py` 的 `SOURCE_CHOICES` 加名字，否则 `--source` 不接受。
5. `README.md` 的来源表补一行：每查询上限、是否需要分页参数。
6. 实测：单源小跑，确认日志里的 `+N` 与预期量级一致，再更新 README 的数字。

## 硬性约束

- **控制台编码**：Windows 下 stdout 是 cp1252，任何含非 ASCII 的日志（查询词、URL）
  必须走 `qdisp()`，否则脚本直接崩。
- **Wikimedia**：`gsrlimit=20`，写成 50 会触发 CirrusSearch too busy。
- **Yahoo JP**：只取 `"url"` 字段且跳过 `yimg.jp`（那是约 200px 的缩略代理），
  再 `strip_query(upgrade_wikimedia(...))` 取原图。
- **去 query 取原图**：Daum/Yahoo JP/VnExpress/印尼站的原图都是去掉 `?tr=...`
  等缩放参数后的裸路径。
- **`_review/sources.csv` 兼作隔离屏蔽表**：`check_identity.py --quarantine`
  把图移走后，`sources.csv` 里的行仍保留；建集启动时据此跳过这些 URL。
  不要清空或丢弃这些行，否则续跑会重新下载被隔离的图。
- **不要结束用户的 Chrome**：Getty 的 CDP 通道只连 `--remote-debugging-port=9222`
  的 portable Chrome（`tmp/chrome132`，解压即用、不写注册表）；不要
  `taskkill chrome.exe`。
- **`--source html`** 缺 `--html` 时必须 `SystemExit`，别静默返回空列表。

## 校验

本项目没有测试套件。改完跑：

```bash
venv/Scripts/python.exe -m ruff check tools/celebrity_dataset/
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py --help
venv/Scripts/python.exe tools/celebrity_dataset/check_identity.py --help
venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'tools/celebrity_dataset'); import cds.build, cds.identity, cds.sources"

# 端到端（会加载 mediapipe，约 30–60 秒），跑完删掉临时目录
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out tmp/refactor_check --source daum --count 2
rm -rf tmp/refactor_check tools/celebrity_dataset/cds/__pycache__ \
       tools/celebrity_dataset/cds/sources/__pycache__
```