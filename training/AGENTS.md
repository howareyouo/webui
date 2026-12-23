# training tools dev notes

Everything for Textual Inversion training lives here: scraping + face-cropping datasets
(`build_dataset.py`, `check_identity.py`), the CLI trainer (`train_embedding.py`), batch scripts
and the workflow/recipe docs.

`build_dataset.py` and `check_identity.py` are only CLI entry points; all scraping logic lives in
the `dataset_builder/` package. Datasets, training logs and templates live under
`training/` (`training/datasets/`, `training/logs/`, `training/textual_inversion_templates/`);
the final embeddings stay in `models/embeddings/` (A1111 layout). Logs can be overridden with
`--log-dir`.

## Directory layout

| Path | Responsibility |
| --- | --- |
| `train_embedding.py` | CLI Textual Inversion trainer (boots the webui modules, no UI); logs go to `training/logs/` by default |
| `logs/` | Training logs: loss csv, settings json, intermediate checkpoints and preview images per run (git-ignored) |
| `textual_inversion_templates/` | Init-text templates (`subject.txt`, `style.txt`, …); `train_embedding.py` points A1111's `--textual-inversion-templates-dir` here |
| `train_batch.sh` | Batch runner over `training/datasets/<dataset>` dirs; runs `train_embedding.py` with `--no-overwrite` |
| `build_dataset.py` | Dataset build entry: argparse is in `dataset_builder/build.py`, this file only has a docstring |
| `check_identity.py` | Identity check entry, argparse in `dataset_builder/identity_check.py` |
| `SKILL.md` | One-shot workflow skill (`celebrity-embedding`): pass a person name, runs build→identity check→pick at least 32→train→validate per this doc |
| `DATASET_BUILDER.md` | Dataset builder manual: sources, CLI options, limitations |
| `dataset_builder/source_config.py` | All constants: headers, per-source URLs, regexes, `DEFAULT_TERMS` |
| `dataset_builder/text_utils.py` | `qdisp` (console-safe output), `clean_html`, `upgrade_wikimedia`, `strip_query` |
| `dataset_builder/download.py` | `fetch_image`: download + size/aspect/format filtering |
| `dataset_builder/image_ops.py` | Sharpness, square crop, average hash, Hamming distance, contact sheet |
| `dataset_builder/face_ops.py` | mediapipe face detection, InsightFace orientation/multi-face check |
| `dataset_builder/build.py` | Candidate aggregation, download→filter→save main loop, resume |
| `dataset_builder/identity_check.py` | medoid similarity, suspect list, quarantine |
| `dataset_builder/sources/__init__.py` | `AGGREGATORS`/`ALL_SOURCES` registry and `dispatch()` |
| `dataset_builder/sources/<name>.py` | One module per source, uniformly returns `[(asset_id, url)]` |
| `docs/training-guide.md` | TI training manual after building a dataset: validated default recipe (at least 32 curated images — originally validated at 24, later measured 24 clearly worse than 32/40; 4 vectors, 150 steps, lr 0.004→0.005 per identity check, `subject.txt`, native `v1-5-pruned-emaonly`; `krystal_jung_v15` tested more natural than darkphoenix `krystal_jung_mv4`), measured parameter variants (vector count, steps, lr schedules) with times/norms and an ArcFace identity table (v15 weakest, lr005 default, v10d400 strongest), celebrity batch profile and top-voted reference profiles, other high-rated routes (8 vectors / long training / LoRA), krystal single-vector baseline, base model choice and native base comparison tests, training acceleration and UI occupancy check (default xformers/SDP/channels_last, 11.4→3.4 s/step; UNet torch.compile was later removed), `training/train_embedding.py` usage, pitfalls and validation |
| `docs/training-recipes.md` | Standalone reference on high-rated training methods distilled from `models/embeddings/celebrity/` archive: JG short training, short-training high-vector, 4000-step 10-vector group, Subject refinement, long-training solo recipes, SoloTI large vectors, high-download extreme-norm warning, with reusable commands, parameter mapping and full profile table |

`indonesia.py` implements both Popbela and IDN Times; they share the same CMS.

## Running

```bash
# Build dataset (auto sources, incl. Korean/Japanese/Vietnamese/Indonesian/Wikimedia/Yandex/360/bing)
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --queries "크리스탈 정,정수정" --count 120

# Re-run on the same dir to top up; use --source to isolate one source
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --source daum --count 10

# Identity consistency check, optional quarantine
venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung --quarantine

# Train an embedding (close the WebUI first)
venv/Scripts/python.exe -u training/train_embedding.py \
    --name krystal_jung --data training/datasets/krystal_jung --steps 4000

# Batch training over several datasets
bash training/train_batch.sh
```

## Adding a source

1. Add URL, headers (and into `SOURCE_HEADERS`), parse regexes in `dataset_builder/source_config.py`.
2. Add a module in `dataset_builder/sources/` returning `[(asset_id, url)]`; asset_id is used for logs and
   dedupe, and must stay stable for the same asset across pages.
3. Register it in `dispatch()` in `dataset_builder/sources/__init__.py` and place it in `AGGREGATORS`
   (`auto` runs it; `ALL_SOURCES` includes it automatically).
4. Add the name to `SOURCE_CHOICES` in `dataset_builder/build.py`, otherwise `--source` rejects it.
5. Add a row to the source table in `DATASET_BUILDER.md`: per-query cap, whether it needs a page parameter.
6. Test: run a small single-source build, confirm the `+N` in the log matches the expected order
   of magnitude, then update the numbers in `DATASET_BUILDER.md`.

## Hard constraints

- **InsightFace models live in the project**: `~/.insightface` is not used; both `face_ops.py` and
  `identity_check.py` pass `root=INSIGHTFACE_ROOT` (project-root `models/insightface/`) to
  `FaceAnalysis`, so any missing model pack downloads there. The `sd-face-editor` extension shares the
  same root through its own `face_editor/inferencers/insightface/paths.py`.
- **Console encoding**: on Windows stdout is cp1252, so any log containing non-ASCII (query terms,
  URLs) must go through `qdisp()`, otherwise the script crashes.
- **Wikimedia**: `gsrlimit=20`; setting it to 50 triggers CirrusSearch too busy.
- **Yahoo JP**: only take the `"url"` field and skip `yimg.jp` (that's a ~200px thumbnail proxy),
  then `strip_query(upgrade_wikimedia(...))` to get the original.
- **Strip query to get originals**: original images on Daum/Yahoo JP/VnExpress/Indonesian sites are
  the bare path with scaling params like `?tr=...` removed.
- **`_review/sources.csv` doubles as the quarantine blocklist**: when `check_identity.py --quarantine`
  moves an image away, its row stays in `sources.csv`; the build skips those URLs on start-up.
  Never clear or drop those rows, otherwise resume re-downloads quarantined images.
- **ThePlace**: both `search/` and person galleries require `Cookie: tp_js=1` (else a 403 challenge page);
  only English names are recognized, and a query whose gallery isn't found is skipped. Thumbnails in
  the listing are 400px `/cache/storage/...-gthumb-gpdatah400.jpg`; derive originals by replacing
  `/cache/storage/` with `/storage/` and stripping the `-gthumb-gpdatah\d+` suffix. Paging is
  `?page=N` (1-based).
- **Don't kill the user's Chrome**: Getty's CDP channel only connects to the portable Chrome with
  `--remote-debugging-port=9222` (`tmp/chrome132`, extracted, no registry writes); don't run
  `taskkill chrome.exe`.
- **`--source html`** without `--html` must raise `SystemExit`; never silently return an empty list.

## Validation

This project has no test suite. After changes run:

```bash
venv/Scripts/python.exe -m ruff check training/
venv/Scripts/python.exe training/build_dataset.py --help
venv/Scripts/python.exe training/check_identity.py --help
venv/Scripts/python.exe training/train_embedding.py --help
venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'training'); import dataset_builder.build, dataset_builder.identity_check, dataset_builder.sources"

# End-to-end (loads mediapipe, ~30–60 s), delete the temp dir afterwards
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out tmp/refactor_check --source daum --count 2
rm -rf tmp/refactor_check training/dataset_builder/__pycache__ \
       training/dataset_builder/sources/__pycache__
```
