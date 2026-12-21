# training

Textual Inversion training toolkit: scrape and curate face datasets, then train embeddings from
the command line without the WebUI.

## Layout

| Path | What it is |
| --- | --- |
| `build_dataset.py` | Scrape images by person name and crop 512×512 faces → `training/datasets/<name>/` |
| `check_identity.py` | Flag (and optionally quarantine) images that don't match the dataset's majority face |
| `dataset_builder/` | Implementation package behind both scripts (sources, download, face/image ops, build loop) |
| `datasets/` | Face-cropped training sets, one directory per person/variant (git-ignored) |
| `train_embedding.py` | CLI trainer for `models/embeddings/<name>.pt` |
| `logs/` | Training run outputs: loss csv, settings json, intermediate checkpoints, preview images (git-ignored) |
| `train_batch.sh` | Batch trainer over several `datasets/<name>` dirs |
| `textual_inversion_templates/` | Templates for the embedding init text (`subject.txt`, `style.txt`, …) used by `train_embedding.py` |
| `DATASET_BUILDER.md` | Dataset builder manual: sources, options, limitations |
| `docs/training-guide.md` | Training manual: validated default recipe, measured variants, pitfalls |
| `docs/training-recipes.md` | Reference on high-rated community training methods |
| `SKILL.md` | End-to-end workflow skill (`celebrity-embedding`): name → dataset → train → validate |
| `AGENTS.md` | Developer notes for changing the tools here |

## Quick start

```bash
# 1. Build a dataset
venv/Scripts/python.exe training/build_dataset.py "krystal jung" \
    --out training/datasets/krystal_jung --count 120

# 2. Check identity consistency (add --quarantine to isolate suspects)
venv/Scripts/python.exe training/check_identity.py training/datasets/krystal_jung

# 3. Train (close the WebUI first)
venv/Scripts/python.exe -u training/train_embedding.py \
    --name krystal_jung --data training/datasets/krystal_jung --steps 4000
```

See `docs/training-guide.md` for the recommended recipe and `DATASET_BUILDER.md` for source details.

## Validation

```bash
venv/Scripts/python.exe -m ruff check training/
venv/Scripts/python.exe training/build_dataset.py --help
venv/Scripts/python.exe training/check_identity.py --help
venv/Scripts/python.exe training/train_embedding.py --help
venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'training'); import dataset_builder.build, dataset_builder.identity_check, dataset_builder.sources"
```
