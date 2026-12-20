# Embedding 训练指南（Textual Inversion）

这份文档固化 2026-12-19 训练 `krystal_jung` 的全部经验：底模选择、脚本用法、踩过的坑、验收步骤，
目标是下次训练任何人的 embedding 时 20 分钟内跑完并一次出可用文件。

## 一句话流程

```bash
# 1. 建集（已有数据集可跳过，续跑会补图）
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "krystal jung" \
    --out train/krystal_jung --queries "크리스탈 정,정수정" --count 300

# 2. 身份隔离（A1111 只读数据集根目录的图，_review/ 子目录会被忽略）
venv/Scripts/python.exe tools/celebrity_dataset/check_identity.py train/krystal_jung --quarantine

# 3. 训练（后台跑，约 3 it/s）
venv/Scripts/python.exe tools/train_embedding.py \
    --name krystal_jung --data train/krystal_jung \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --steps 2400 --lr 0.002 --image-every 400 --save-every 400 \
    --log-dir textual_inversion/run4 > tmp/train_ti.log 2>&1

# 4. 取样验收（另一个进程，约 20 秒）
venv/Scripts/python.exe tools/train_embedding.py \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --sample "a close-up photo of (krystal_jung:0.5), a korean woman, natural skin texture, natural light, 35mm photo" \
    --sample-count 2 --sample-out tmp/ti_samples/check
```

## 最重要：CLIP skip 必须和基础向量所在空间对齐

- `config.json` 的 `CLIP_stop_at_last_layers` 当前是 **2**，而 celebrity 那批 `.pt`
  （`sd_checkpoint_name` 为 `v1-5-pruned*`）是在 **clip skip=1** 下训练的。skip=2 训练时，
  向量范数只涨到 ~2.4（celebrity 批 7–12），采样和训练预览都会崩成乱码色块。
- `tools/train_embedding.py` 现在有 `--clip-skip`，**默认 1**，在 `initialize()` 之后覆盖
  `shared.opts.CLIP_stop_at_last_layers`，不受 `config.json` 影响。训练和 `--sample` 都生效。
- 如果要用在用户 UI（skip=2）里，用 skip=1 训出来的 embedding 在 UI 里会略弱；
  让 UI 也能用就训练时 `--clip-skip 2` 但范数上不去、不稳定。**推荐统一 skip=1**，
  或在 UI Settings 里把 CLIP stop at last layers 改成 1。`--sample` 能出正常脸只说明
  采样端 skip 与训练端一致。
- 判断是否“训练崩了”：载入 `.pt` 看向量范数，`< 4` 十有八九是 skip 不匹配。

## 底模必须选写实 SD1.5

- 仓库 `config.json` 默认的 `asian/dksAnimeMergeV10` 是动漫融合模型（融合来源含 `animerge_v25`）。
  用它训真人 TI，身份学不出来，预览是花屏 / 像素化人脸。**训练前先 `--ckpt` 换写实底模。**
- `E:\SDDownloads` 里的 2.1–2.5 GB 文件已逐个核对 `safetensors` header，都是 SD1.5，可直接用于 TI：
  `darkphoenixRealisticV10`（本次最终选用）、`anotherRealisticMix3`、`qchanRealisticMix_v40`、
  `dogemix_v20`、`dreamPhotoFluxAll`、`bravoForesight_mk2`。
- 同一套 `--sample` 提示词 + 种子，换底模就能横向对比，先看基线再开训。
- 验收时把同一个 embedding 放到两个底模上各出一张图，避免“只是底模不对”的误判。

## 训练参数（已验证可用）

| 参数 | 值 | 说明 |
| --- | --- | --- |
| clip_skip | 1（脚本默认） | 必须与 celebrity 批一致；skip=2 训练会崩 |
| steps | 2400（292 张 ≈ 8 epoch） | 6000 步会过拟合 |
| lr | 0.002 | 0.005 步子太大，向量范数 4.41 就变形 |
| batch / gradient_step | 1 / 1 | 和 UI 默认一致 |
| 分辨率 | 512×512，varsize 关 | 数据集本来就裁成 512 方块 |
| template | `subject.txt` | 数据集无 `.txt` 字幕，文件名即 placeholder |
| latent_sampling | `once` | 290 张预编码约 1 分钟，之后每步只前向+反向 |
| save / image every | 400 / 400 | 每 400 步存中间 `.pt` 和一张预览图 |
| clip_grad | disabled | 和 UI 默认一致 |

耗时参考（RTX 4070，**与浏览器里的 webui 同时占卡**）：约 2.9–3.0 it/s，2400 步 = 16 分钟。
独占 GPU 大约 3.5–4 it/s。预览图每张约 3 秒（20 步 Euler a）。

## 提示词怎么用这个 embedding

- 权重 **0.5–0.7** 最自然：`(krystal_jung:0.5)` 出写实照片；`0.7` 仍自然但五官更像；
  裸写 `krystal_jung`（权重 1.0）会出现面具感 / 浓妆 / 塑料脸，**不代表训练失败**。
- 每个 400 步的中间 `.pt` 都保留在 `<log-dir>/<日期>/<name>/embeddings/`，
  如果 2400 步偏重可以回退用 1600 或 2000 步的存点，不用重训。

## 踩过的坑（都已修复，改代码时别回退）

1. **torch 2.7 保存格式**：`torch.save` 写出的 zip 里多了 `.format_version`、`.storage_alignment`，
   `modules/safe.py` 的 `allowed_zip_names_re` 没放行，导致**所有** embedding 加载被安全校验拒绝
   （`Unable to load Textual inversion embedding due to data issue`，随后训练 `KeyError`）。
   白名单已补这两个条目。`--disable-safe-unpickle` 启动的 UI 不走这条校验。
2. **跨盘 checkpoint**：`--ckpt E:/...` 时 `modules/util.py` 的 `st()` 调 `os.path.relpath(file, "models")`
   抛 `ValueError`（Windows 不同盘符无法求相对路径），模型加载直接失败。已加 `except ValueError` 回退。
3. **同进程热启动**：`train_embedding` 从 `embedding_db.word_embeddings[name]` 取向量，
   如果同名 `.pt` 在进程内已加载，`create_embedding` 写的新文件不会进入内存，训练会从旧 `step` 继续。
   `tools/train_embedding.py` 已改为 `load_textual_inversion_embeddings(force_reload=True)`，
   新进程从 0 开始。手动改脚本时保持 `force_reload=True`。
4. **预览图不代表效果**：训练器自带的 20 步预览图受随机种子、底模、权重影响，经常是花屏或拼贴。
   判断文件是否可用只用 `--sample`（28 步、固定种子）。
5. **UI 为什么用不了**：本机 7860 是用户的 Gradio UI，**没有启 `--api`**，`/sdapi/*` 全部 404。
   不要试图通过 HTTP 接口训练，也不要重启用户 UI；直接走 `tools/train_embedding.py`。
6. **GPU 争抢**：用户 UI 常驻占用约 5 GB，训练再占约 5–6 GB，4070 12 GB 能同时跑。
   但启动训练前先看 `nvidia-smi`，剩余不足 2 GB 会 OOM。
7. **数据集里不能被训练器读到的文件**：`PersonalizedBase` 用 `os.listdir(data_root)` 枚举，
   子目录（`_review/`）被当成坏图静默跳过；`sources.csv` 也跳过。所以隔离过的图留在子目录里即可。

## 验收清单

```python
# step / 形状 / 底模
venv/Scripts/python.exe -c "import torch; d=torch.load('models/embeddings/krystal_jung.pt', map_location='cpu', weights_only=False); v=next(iter(d['string_to_param'].values())); print(d['step'], tuple(v.shape), d['sd_checkpoint_name'])"
```

- `step` 等于目标步数，shape `(1, 768)`（SD1.5），checkpoint 是写实底模。
- `--sample` 的输出里脸是写实照片质感，能看出本人特征。
- 训练日志尾部有 `finished: step=... elapsed=...` 和 `result: ...`，没有 `Error training embedding`。

## 脚本参考

`tools/train_embedding.py` 复用 `modules.textual_inversion.train_embedding`，只做三件事：
启动 webui 模块（`initialize.imports` → `initialize.check_versions` → `initialize.initialize`，
带 `--skip-load-model-at-start`）、显式触发 `shared.sd_model` 同步加载、调用训练或取样。

- `--clip-skip`：默认 1，覆盖 `config.json` 的 `CLIP_stop_at_last_layers`。
- `--ckpt`：任意路径的 SD1.5 checkpoint，跨盘可用；不传则读 `config.json` 的当前模型。
- `--name` / `--data`：embedding 名（写 `models/embeddings/<name>.pt`）与数据集目录。
- `--steps` / `--lr` / `--image-every` / `--save-every`：见上表。
- `--sample "...":` 只出图不训练，配 `--sample-count`、`--sample-seed`、`--sample-out`。
- 训练中途想停：Ctrl+C 或停后台任务，已保存的中间 `.pt` 不受影响；
  最终文件只在训练正常结束时覆盖 `models/embeddings/<name>.pt`。
