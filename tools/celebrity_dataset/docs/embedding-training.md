# Embedding 训练指南（Textual Inversion）

这份文档固化以下经验，目标是下次训练任何人的 embedding 时一次出可用文件：

- **默认配方（2026-12-20 实测验收）**：24 张精选图、4 向量、150 步、lr 0.004，
  底模用已下载的原生 `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`。
  按该配方训练的 `krystal_jung_v15` 在 4 个底模、3 个种子下均出自然写实人脸，
  优于在 darkphoenix 上训练的 `krystal_jung_mv4`（后者同参数下明显风格化）。
  新人物默认用原生 base + 本风格训练。
- **训练加速（2026-12-20 实测，已默认开启）**：xformers + SDP + channels_last + torch.compile UNet，
  约 3.4 s/step（基线 11.4 s/step，150 步约 8–10 分钟）；训练前自动检测 7860/7861，
  UI 在运行时会提示先关闭（最多等 120 秒）。
- 2026-12-19 训练 `krystal_jung` 的踩坑与单向量基线流程（292 张、2400 步、16 分钟），
  只在数据集很大或需要复用旧流程时使用。
- 2026-12-20 对 `models/embeddings/celebrity/`（83 个 `.pt`、106 份 `.info`）的逐项分析，
  以及高赞 JG/SoloTI 系作者公开的配方（[JG settings as of July 2023](https://imgur.com/a/d348H3k)）。
  存档里的配方族、可复用命令与完整档案表见独立文档
  [`celebrity-training-methods.md`](celebrity-training-methods.md)。

想要 celebrity 批那种质量，用「从大集精选 24 张 + 4 向量 + 150 步短训 + `subject.txt`」；
后文另列 8 向量、长训、LoRA 等其它高评价路线。

## Celebrity 批的画像（本地存档实测）

- 底模：几乎全是原生 SD1.5（`v1-5-pruned-emaonly` 44、`v1-5-pruned` 11、`sd-v1-4` 6），
  clip skip 1、512×512；另有 3 个 1024 维的 SD2.1 文件。
- 向量数：80 个 SD1.5 `.pt` 里 79 个是多向量（2–10 为主，最高 50），单向量只有 1 个。
- 步数：中位数 3000，范围 129–10999；`.info` 描述里的训练集集中在 12–40 张，且强调 closeups。
- 单向量范数（总范数 / √向量数）：p10 / 中位 / p90 = 1.06 / 6.84 / 12.16。
  高赞 JG 短训（4–8 向量、119–140 步、15 张图）单向量范数只有 1.0–1.4。
- 高赞样本：`emwats0n`（644 赞，140 步，4 向量，`v1-5-pruned-emaonly`）、
  `koh_amberheard`（589 赞，8000 步，10 向量）、`eliol69`（503 赞，2999 步，12 向量）、
  `emmastone`（369 赞，7499 步，2 向量）。

## 高赞 celebrity embedding 参考档案（本地存档）

从本地 `models/embeddings/celebrity/` 的 83 个可读 SD1.5 `.pt` 按点赞/下载筛出，
参数（向量数、step、底模、单向量范数）是把 `.pt` 实际加载后测得的：

| 文件 | 人物（系列） | 赞 / 下载 | 向量 | 步数 | 底模 | 单向量范数 | 数据集 / 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 | 140 | v1-5-pruned-emaonly | 1.00 | 15 张图，JG 设置 |
| `j3nna0rt3ga` | Jenna Ortega [JG] | 186 / 2671 | 4 | 135 | v1-5-pruned-emaonly | 1.01 | 15 张图；作者换掉 6 张重训，称旧版微笑时不像 |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 | 130 | v1-5-pruned-emaonly | 1.06 | 15 张图，JG 设置 |
| `emst0ne` | Emma Stone | 68 / 609 | 8 | 135 | v1-5-pruned-emaonly | 1.05 | 15 张图，JG 设置；8 向量短训样本 |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 | 135 | v1-5-pruned | 1.37 | 同上系列的另一版 |
| `NaomiScott` | Naomi Scott | 68 / 584 | 16 | 150 | v1-5-pruned-emaonly | 1.36 | 短训高向量数样本 |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 | 120 | v1-5-pruned-emaonly | 1.02 | 15 张图；作者另发 130 步版 `mbe11ucci_130`（1.05），称脸显老一些 → 中间检查点要挑 |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 | 1000 | v1-5-pruned-emaonly | 2.35 | 18 张图，作者 “usual settings” |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 | 1000 | v1-5-pruned-emaonly | 3.41 | 18 张图，同一设置；向量数不同范数也不同 |
| `jenniferc` | Jennifer Connelly | 33 / 359 | 4 | 1675 | v1-5-pruned-emaonly | 3.97 | 24 张图，GA 6（最接近本机 mv4 的图数） |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 | 2749 | sd-v1-5-pruned-emaonly | 6.30 | `koh_` 长训系列 |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 | 2999 | v1-5-pruned | 5.80 | 高赞长训 |
| `emiliaCl1` 等 | Emilia Clarke / Emily Blunt / Jessica Alba / Emma Stone / Naomi Scott | 35–84 / 413–891 | 6–10 | 4000 | v1-5-pruned-emaonly | 6.67–7.20 | 4000 步系列（`emiliaCl1`、`emilyB3`、`jessicaAlb`、`emmaSto1`、`naomiSco1`、`elizaD1`、`evagr33n`），范数集中在 7 左右 |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 | 4200 | sd-v1-5-pruned | 6.13 | 18 张图，2 向量长训 |
| `evagreen` | Eva Green | 28 / 353 | 2 | 4179 | v1-5-pruned-emaonly | 7.74 | 40 张图，lr 0.005，batch 1 / GA 1 |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3 | 4476 | v1-5-pruned-emaonly | 6.81 | 高质量人脸 closeups，翻转并裁剪后训练 |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3 | 5433 | v2-1_512-nonema | 6.28 | SD2.1（1024 维）；分段 lr + grad clip norm 0.1，14 张图 |
| `AnyaT_SoloTI` | Anya Taylor-Joy | 72 / 771 | 38 | 6000 | v1-5-pruned-emaonly | 8.72 | SoloTI 大向量数系列（同系列 `EvaG_SoloTI` 19 向量 / 200 步、`SaoirseR_SoloTI` 38 向量 / 200 步） |
| `emmastone` | Emma Stone | 369 / 4291 | 2 | 7499 | sd-v1-4 | 7.07 | 高赞老长训，2 向量 |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 | 8000 | sd-v1-5-pruned-emaonly | 11.22 | 本地最高赞长训，范数 11.2 |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 | 10999 | v1-5-pruned | 9.40 | 10999 步，作者标注 v1.2 |

备注：`mbe11ucci` 在 `.info` 里没有点赞统计（下载 2274）；`emwats0n` 描述里的 “140-step”
对应存档 `step=140`，而 `gg4d0t`/`j3nna0rt3ga` 描述写 130/135、存档 `step=129/134`，
差 1 步是 A1111 的步数计数口径，不影响复刻。

从这些高赞档案可复用的结论：

- **短训组（≤300 步，20 个）**：JG 系 130–150 步、4–8 向量、15 张图、原生 SD1.5，
  单向量范数 1.0–1.4（`NaomiScott` 16 向量 1.36；例外 `Dana Scully` 250 步 5.04）。
  本机 `krystal_jung_mv4`（150 步、4 向量、norm 1.24）正落在这个区间。
- **中长训组（>300 步，63 个）**：1000–11000 步、以 2–12 向量为主（另有 26/38 向量的 SoloTI），
  单向量范数多落在 2.4–11.2；4000 步、10 向量那批范数稳定在 6.7–7.2，
  可作为“想更强身份绑定”时的目标区间。
- **底模共同点**：高赞文件几乎全部是原生 SD1.5（`v1-5-pruned-emaonly` / `v1-5-pruned` /
  `sd-v1-4`）。官方 `v1-5-pruned-emaonly.safetensors` 已下载到
  `models/Stable-diffusion/`（4,265,146,304 字节，
  SHA-256 `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`），
  可直接作为 `--ckpt` 使用。
- **数据比步数重要**：`j3nna0rt3ga` 是换掉 6 张不理想图后重训才满意；`abrie_subject` 明确用
  高质量人脸 closeup 翻转+裁剪；`jenniferc` 用 24 张图 + GA 6 就到 norm 3.97。
- **步数不是越高越好**：同一作者把 Monica Bellucci 从 120 步训到 130 步，作者称 130 步版
  看起来更显老——短训务必保留中间检查点（本机每 15–25 步存一份）逐一对比。

## 默认配方：celebrity 风格多向量短训（已实测 v15）

### 2026-12-20 实测：`krystal_jung_mv4`（darkphoenix 版，保留为备选）

从 `train/krystal_jung/`（292 张）中按清晰度/人脸占比/去重初筛并人工复选，取 24 张自然光
人脸照（无 `.txt` 标签，根目录只放 jpg，来源清单与拼图见数据集 `_review/`），命令：

```bash
venv/Scripts/python.exe -u tools/train_embedding.py \
    --name krystal_jung_mv4 --data train/krystal_jung_mv4 --vectors 4 \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir textual_inversion/krystal_jung_mv4
```

| 项目 | 值 |
| --- | --- |
| 数据集 | 24 张（3 的倍数），无 captions，`subject.txt` |
| 向量 / 步数 / lr | 4 向量 / 150 步 / `0.004` 常数 |
| batch / gradient-step | 3 / 8（`N // 3`；15 张用 5，30 张用 10，1 step = 1 epoch） |
| 底模 / clip skip | darkphoenixRealisticV10 / 1 |
| latent 采样 / 保存 | `deterministic` / 每 25 步存 `.pt` 和预览图 |
| 耗时 | 47.8 分钟（约 19 s/it；当时未开训练加速且与用户 Gradio UI 共用 RTX 4070；现默认加速后同配置约 8–10 分钟） |
| 产物 | `models/embeddings/krystal_jung_mv4.pt`：step 150、shape `(4, 768)`、单向量范数 1.24 |
| 验收 | 用户反馈效果优于 `krystal_jung` 单向量基线 |
| 使用提示 | 提示词权重先用 `0.5–0.8`；1.0 容易偏精修/浓妆感 |

### 2026-12-20 实测：`krystal_jung_v15`（原生 base 版，当前推荐）

同一数据集（`train/krystal_jung_mv4` 的 24 张）与 mv4 完全相同的参数，只把 `--ckpt`
换成官方 `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`：

```bash
venv/Scripts/python.exe -u tools/train_embedding.py \
    --name krystal_jung_v15 --data train/krystal_jung_mv4 --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir textual_inversion/krystal_jung_v15
```

| 项目 | 值 |
| --- | --- |
| 数据集 / 参数 | 同 mv4（24 张、4 向量、150 步、lr 0.004、batch 3 / grad-step 8、`subject.txt`） |
| 底模 / clip skip | `v1-5-pruned-emaonly.safetensors`（sha256 `6ce0161689…`）/ 1 |
| 耗时 | 77.5 分钟（约 18.7–30.6 s/it；当时未开训练加速且与 UI 共用 RTX 4070，原因见“训练加速”一节；现默认加速后同配置约 8–10 分钟） |
| 产物 | `models/embeddings/krystal_jung_v15.pt`：step 150、shape `(4, 768)`、单向量范数 **1.37** |
| 中间检查点 | `textual_inversion/krystal_jung_v15/2026-12-20/krystal_jung_v15/embeddings/krystal_jung_v15-{25,50,75,100,125,150}.pt` + 同名预览图 |
| 对比验收 | 种子 1234 / 42 / 202，权重 0.7，提示词 `a close-up photo of (<name>:0.7), a korean woman, natural light, 35mm photo`，28 步 Euler a；在 vanilla、darkphoenix、anotherRealisticMix3、qchanRealisticMix_v40 四个底模上 v15 全部自然写实；mv4 同条件全部明显风格化/塑料感，在 vanilla 上更出现老者面孔 |
| 对比图 | `tmp/ti_samples/v15cmp_sheet.jpg`（4 底模 × 种子 1234）、`tmp/ti_samples/v15cmp2_sheet.jpg`（vanilla/darkphoenix × 种子 42/202）；原图在 `tmp/ti_samples/v15cmp/`、`tmp/ti_samples/v15cmp2/` |

经验：

- 原生 base 不只是“分享用”：在同样数据/步骤/lr 下，它训出的 v15 比 darkphoenix 的 mv4
  明显更自然，说明高赞 JG 系坚持用 `v1-5-pruned-emaonly` 有实际原因。
- 以后新人物默认用原生 base；中间 `.pt` 仍要逐份对比（v15 范数 1.37 vs mv4 1.24 都落在
  1.0–1.4 区间，范数本身不能区分优劣，必须看出图）。
- 输出文件命名区分底模；如需替换 UI 里正在用的 `mv4`，在扩展/Embedding 面板刷新后选
  `krystal_jung_v15`，或告诉我改名覆盖。

经验：

- `--vectors 4` 是相对单向量基线提升最大的参数，输出 `(4, 768)`（celebrity 存档也有 8 向量版本）。
- 首轮保持无 captions 的 `subject.txt`：24 张直接精选 jpg 即可，不需要先写 `.txt`。
- 中间 `.pt` 每 15–25 步存一份，挑身份最像的一步覆盖到 `models/embeddings/<name>.pt`；
  短配方 140–200 步封顶，不要直接照搬单向量基线的 2400 步。
- 带 captions 的 15 张变体（`subject_filewords.txt` + shuffle tags + tag drop 0.1）曾试过
  `krystal_jung_mv4b`，跑到 80/150 步中止，未完成验收，不作为推荐；新人物先按无 captions 的默认配方。
- `PersonalizedBase` 会把 `gradient_step` 夹到 `min(gradient_step, N // batch_size)`，
  所以 `--batch-size 3 --gradient-step N//3` 时每个优化步正好 1 个 epoch
  （15 张时填 15 也只会生效 5；30 张为 10）。N 不是 3 的倍数时用 `--batch-size 1 --gradient-step N`。

### 通用流程（新人物的默认走法）

```bash
# 1. 建集：先抓 60–100 张候选（已有大集可直接复用）
venv/Scripts/python.exe tools/celebrity_dataset/build_dataset.py "Person Name" \
    --out train/person --queries "..." --count 80

# 2. 身份隔离 + 手工精选：根目录只留 24 张最清晰、角度多样的自然光正脸/半侧脸特写，
#    其余移到子目录（A1111 训练只读根目录）；N 取 3 的倍数方便 batch 3
venv/Scripts/python.exe tools/celebrity_dataset/check_identity.py train/person --quarantine

# 3. 训练（以 24 张为例；15 张把 --gradient-step 改成 5）
#    底模用原生 v1-5-pruned-emaonly（实测比 darkphoenix 更自然）；也可换其他写实底模
#    训练前先关闭 WebUI：脚本会检测 7860/7861 并最多等 120 秒，超时不启动
#    加速（xattention + torch.compile UNet）默认已开，无需加参数
venv/Scripts/python.exe tools/train_embedding.py \
    --name person_name --data train/person --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 25 --image-every 25 --log-dir textual_inversion/person_jg

# 4. 取样验收（见下文验收清单）
venv/Scripts/python.exe tools/train_embedding.py \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --sample "a close-up photo of (person_name:0.7), a woman, natural light, 35mm photo" \
    --sample-count 2 --sample-out tmp/ti_samples/check
```

### JG 系作者公开设置（配方来源）

lr `0.004`、Gradient clipping `disabled`、batch size `3`、
gradient accumulation steps = 数据集张数、512×512、max steps `140–160`；
template 用带 `[filewords]` 的 `custom_subject_filewords.txt`（仓库对应 `subject_filewords.txt`），
开启 shuffle tags、tag drop out `0.1`、latent sampling `deterministic`，每 10 步存 `.pt` 和预览。
成品 shape `(4, 768)`（部分版本 `(8, 768)`），多数作者用 15 张精选特写。
本机验证的 `krystal_jung_mv4` 用 `subject.txt` 无 captions 同样成立；`.txt` 标签 +
`--shuffle-tags --tag-drop-out 0.1` 属于可选增强，每张图都有非身份属性描述时再用。

## 其它高评价的训练方式 / 参数（按建议尝试顺序）

1. **原生 `v1-5-pruned-emaonly` 底模（官方 base 已就位）**：celebrity 高赞文件（如 `emwats0n`）
   多数在官方 SD1.5 base 上训练，跨底模泛化最好。本机已下载到
   `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`（SHA-256 见上），
   同一命令只换 `--ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors` 即可对比。
   实测它与 `darkphoenixRealisticV10` 的 CLIP text encoder 余弦 1.00000、相对 L2 差 0.25%，
   本地自用差距极小；要做可分享/跨未知模型版本时用它重训。
2. **8 向量 / 30–40 张图**：celebrity 存档 80 个 SD1.5 `.pt` 里 2–10 向量为主（最高 50），
   成品也有 `(8, 768)` 的版本。图更多时 `--vectors 8`、`--gradient-step N//3`、
   步数 180–250；或前 150 步常数后衰减：`--lr "0.004:150, 0.001:100"`。
3. **长训经典配方（高赞，但耗时是短训的数倍）**：2–10 向量、15–40 张图、1000–8000 步、
   `lr 0.002–0.005`。celebrity 高赞样本：`koh_amberheard`（589 赞，8000 步，10 向量）、
   `eliol69`（503 赞，2999 步，12 向量）、`emmastone`（369 赞，7499 步，2 向量）、
   `evagreen`（4180 步 @ 0.005，40 张）。或 `scarjo_subject` 公开设置：14 张、3 向量、
   batch 1、GA 4、梯度裁剪 norm 0.1、分段 lr：

```bash
venv/Scripts/python.exe tools/train_embedding.py \
    --name person_name --data train/person --vectors 3 \
    --ckpt E:/SDDownloads/darkphoenixRealisticV10.safetensors \
    --batch-size 1 --gradient-step 4 \
    --lr "0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001" \
    --clip-grad-mode norm --clip-grad-value 0.1 \
    --steps 5000 --save-every 500 --image-every 0 \
    --log-dir textual_inversion/person_long
```

长训单向量范数会到 5–12，短配方效果不够时再上。

4. **逐图 captions（风格锁死/过拟合时用）**：每图配同名 `.txt`，只写非身份属性
   （发型、服装、场景、光线、角度，不写人名），改用
   `--template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1` 复刻 JG 模板。
   本次先跑通无 captions 的默认配方；有明确风格绑定迹象时再加 captions 做对照。
5. **LoRA / 其它网络（身份上限更高，但不再是 embedding）**：Textual Inversion 只训练 CLIP
   文本端，身份细节有上限；同一批数据改做 LoRA（rank 8–32、约 1000–2000 步、lr 1e-4）
   通常更像本人，代价是需按底模加载、文件更大。embedding 场景先把上面 1–4 试完。
6. **数据侧收益往往大于调参**：从大集按清晰度/人脸占比/相似度初筛后人工复选，排除重滤镜、
   浓妆棚拍、遮挡和重复图；保留自然光、多角度、不同表情，训练集 24 张左右就够。

## 基线流程：krystal_jung（292 张、单向量、2400 步）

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

### krystal_jung 基线参数（已验证可用）

| 参数 | 值 | 说明 |
| --- | --- | --- |
| clip_skip | 1（脚本默认） | 必须与 celebrity 批一致；skip=2 训练会崩 |
| vectors | 1 | 292 张图配单向量；celebrity 风格改用 4–8 |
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

## 最重要：CLIP skip 必须和基础向量所在空间对齐

- `config.json` 的 `CLIP_stop_at_last_layers` 当前是 **2**，而 celebrity 那批 `.pt`
  （`sd_checkpoint_name` 为 `v1-5-pruned*`）是在 **clip skip=1** 下训练的。skip=2 训练时，
  向量范数只涨到 ~2.4，采样和训练预览都会崩成乱码色块。
- `tools/train_embedding.py` 现在有 `--clip-skip`，**默认 1**，在 `initialize()` 之后覆盖
  `shared.opts.CLIP_stop_at_last_layers`，不受 `config.json` 影响。训练和 `--sample` 都生效。
- 如果要用在用户 UI（skip=2）里，用 skip=1 训出来的 embedding 在 UI 里会略弱；
  让 UI 也能用就训练时 `--clip-skip 2` 但范数上不去、不稳定。**推荐统一 skip=1**，
  或在 UI Settings 里把 CLIP stop at last layers 改成 1。`--sample` 能出正常脸只说明
  采样端 skip 与训练端一致。
- 判断是否“训练崩了”：先确认训练和采样两端 skip 一致，再载入 `.pt` 看**单向量范数**
  （`vec.norm() / sqrt(vec.shape[0])`）。长训单向量常在 4–12，但 celebrity 高赞 JG 短训
  只有 1.0–1.4，范数低不等于失败；最终以 `--sample` 出图为准。

## 底模必须选写实 SD1.5

- 仓库 `config.json` 默认的 `asian/dksAnimeMergeV10` 是动漫融合模型（融合来源含 `animerge_v25`）。
  用它训真人 TI，身份学不出来，预览是花屏 / 像素化人脸。**训练前先 `--ckpt` 换写实底模。**
- `E:\SDDownloads` 里的 2.1–2.5 GB 文件已逐个核对 `safetensors` header，都是 SD1.5，可直接用于 TI：
  `darkphoenixRealisticV10`（krystal 最终选用）、`anotherRealisticMix3`、`qchanRealisticMix_v40`、
  `dogemix_v20`、`dreamPhotoFluxAll`、`bravoForesight_mk2`。
- celebrity 批是在原生 `v1-5-pruned-emaonly` / `v1-5-pruned` 上训的，因此能跨写实模型通用。
  本机已下载官方 `models/Stable-diffusion/v1-5-pruned-emaonly.safetensors`（4.0 GiB fp32，
  SHA-256 `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`，safetensors
  校验 key 1145 个），**现在作为默认训练底模**。
- 原生 base 与本地写实模型的 CLIP text encoder 实测几乎同源：对 `darkphoenixRealisticV10`、
  `anotherRealisticMix3`、`qchanRealisticMix_v40` 余弦均为 1.00000、相对 L2 差仅 0.24%–0.29%；
  本地写实模型两两之间余弦也 ≈1.0000（相对 L2 差 0.2%–1.0%）。
  **但训练结果差异可以很大**：同数据同参数下，vanilla 训出的 `krystal_jung_v15` 在 4 个底模、
  3 个种子下全部自然写实，darkphoenix 训出的 `krystal_jung_mv4` 同条件全部风格化/塑料感
  （见上文 v15 对比验收）。所以新人物统一用原生 base，不要只因 text encoder 像就混用融合底模。
- 早期在 `darkphoenixRealisticV10` 上训的 `krystal_jung`（单向量）和 `krystal_jung_mv4`
  （4 向量）都保留；mv4 在 UI 中仍可用，但新训练优先 `krystal_jung_v15`。
- 调用 `--ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors` 即可，无需其它改动。
- 同一套 `--sample` 提示词 + 种子，换底模就能横向对比，先看基线再开训。
- 验收时把同一个 embedding 放到两个底模上各出一张图，避免“只是底模不对”的误判。

## 训练加速与 UI 占用检查（默认开启）

`tools/train_embedding.py` 默认开启全部训练加速，训练命令与上文完全一致，无需额外参数。

### 2026-12-20 基准实测

条件：RTX 4070 12 GB 空闲（UI 未占模型），`train/krystal_jung_mv4` 24 张、4 向量、
batch 3、gradient-step 8、lr 0.004、原生 `v1-5-pruned-emaonly`。

| 配置 | 实测 | 150 步预估 |
| --- | --- | --- |
| 基线：未开注意力优化（`training_xattention_optimizations=False` → `undo_optimizations()`，且无 `--xformers`） | 4 步 45.7 s，**11.42 s/step** | 约 29 分钟 |
| `--xformers --opt-sdp-attention --opt-channelslast` + `training_xattention_optimizations=True` | 4 步 13.7 s，**3.42 s/step**（约 3.3×） | 约 8–9 分钟 |
| 再加 `--compile-unet`（当前默认） | 冷缓存首次编译 193 s，之后约 **2 s/step**（热缓存首次约 30 s）；显存约 6.5 GB | 约 8–9 分钟总时长 |

- 之前 mv4（47.8 分钟）/ v15（77.5 分钟）慢的原因：
  - `shared.opts.training_xattention_optimizations` 默认 False，`textual_inversion.train()` 会调 `undo_optimizations()`；
  - 独立脚本启动时没有传 `--xformers`，`modules/import_hook.py` 会把 `sys.modules["xformers"]` 置 None；
  - 与运行中的 WebUI 共用 GPU（当时显存 11.6/12.3 GiB、利用率 100%）。
  现在三项都已处理：脚本默认传 `--xformers --opt-sdp-attention --opt-channelslast --compile-unet`，
  并在 `initialize()` 后强制 `training_xattention_optimizations=True`。
- 启动日志会打印 `training accelerations: xattention=True compile_unet=True` 与
  `attention optimizer: xformers`；出现这两行说明加速生效。
- 兼容性排查时可关：`--no-xattention`（关注意力优化）、`--no-compile-unet`（关 torch.compile）。

### 训练前关 WebUI（默认检查）

脚本在加载模型前检查 `127.0.0.1:7860` / `127.0.0.1:7861` 是否有 WebUI 在监听：

- 检测到 UI：打印 WARNING，等待最多 `--ui-wait` 秒（默认 120）让用户关闭；
  超时则不启动训练，退出码 2。
- `--allow-running-ui`：忽略检查继续训练（与 UI 共用 GPU，会明显变慢）。
- `--ui-wait 0`：检测到 UI 直接退出，不等待。
- `--sample` 取样模式不检查（只出图，不长时间占卡）。

## 提示词怎么用这个 embedding

- 单向量（krystal 基线）权重 **0.5–0.7** 最自然：`(krystal_jung:0.5)` 出写实照片；`0.7` 仍自然但五官更像；
  裸写 `krystal_jung`（权重 1.0）会出现面具感 / 浓妆 / 塑料脸，**不代表训练失败**。
- 多向量（celebrity 风格）先从 `0.5–0.8` 试，再对比 `1.0`；权重作用于全部向量，容易过强。
- 每个中间 `.pt` 都保留在 `<log-dir>/<日期>/<name>/embeddings/`，挑最好的一步复制到
  `models/embeddings/<name>.pt` 再 `--sample` 即可，不用重训。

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
6. **GPU 争抢**：用户 UI 常驻占用约 5 GB，训练再占约 5–6 GB，4070 12 GB 能同时跑但明显变慢。
   脚本现在默认检测 7860/7861 并等待 UI 关闭；确实要共用时加 `--allow-running-ui`，
   并先用 `nvidia-smi` 确认剩余显存（不足 2 GB 会 OOM）。
7. **数据集里不能被训练器读到的文件**：`PersonalizedBase` 用 `os.listdir(data_root)` 枚举，
   子目录（`_review/`）被当成坏图静默跳过；`sources.csv` 也跳过。所以隔离过的图留在子目录里即可。
8. **短配方的 steps 不等于图像通过数**：有效 GA 会被夹到 `min(gradient_step, N // batch_size)`；
   用 `batch 3 + gradient-step N//3` 时 1 step = 1 epoch。照搬 krystal 的 2400 步到 15 张小集
   等于几千个 epoch，必过拟合（除非这就是想要的人脸查表效果）。
9. **训练加速别回退**：`training_xattention_optimizations` 在 A1111 默认 False，
   且独立进程不传 `--xformers` 会被 `import_hook.py` 屏蔽；任一缺失都会从 3.4 s/step 退化到 11.4 s/step。
   `tools/train_embedding.py` 已默认开启并覆盖，改脚本时保留默认 `--xattention` 与 `--compile-unet`。

## 验收清单

```python
# step / 形状 / 底模 / 单向量范数
venv/Scripts/python.exe -c "import math, torch; d=torch.load('models/embeddings/person_name.pt', map_location='cpu', weights_only=False); v=next(iter(d['string_to_param'].values())); print(d['step'], tuple(v.shape), d['sd_checkpoint_name'], round(float(v.float().norm())/math.sqrt(v.shape[0]), 2))"
```

- `step` 等于目标步数，shape `(N, 768)`（SD1.5，N 为 `--vectors`），checkpoint 是底模名。
- 单向量范数参考：短配方约 1–3，长训 4–12；不要只凭范数判定成败。
- `--sample` 的输出里脸是写实照片质感，能看出本人特征；固定种子、两个底模、多个权重各看一张。
- 训练日志尾部有 `finished: step=... elapsed=...` 和 `result: ...`，没有 `Error training embedding`。

## 脚本参考

`tools/train_embedding.py` 复用 `modules.textual_inversion.train_embedding`，只做几件事：
启动 webui 模块（`initialize.imports` → `initialize.check_versions` → `initialize.initialize`，
带 `--skip-load-model-at-start`）、检测并等待 WebUI 关闭、设置训练加速、显式触发
`shared.sd_model` 同步加载、调用训练或取样。

- `--xattention` / `--no-xattention`：默认开，传 `--xformers --opt-sdp-attention --opt-channelslast`
  并强制 `training_xattention_optimizations=True`。
- `--compile-unet` / `--no-compile-unet`：默认开，用 torch.compile 编译 UNet（首次约 30–193 秒）。
- `--allow-running-ui` / `--ui-wait N`：WebUI 在 7860/7861 运行时允许强行训练 / 调整等待秒数（默认 120）。

- `--clip-skip`：默认 1，覆盖 `config.json` 的 `CLIP_stop_at_last_layers`。
- `--ckpt`：任意路径的 SD1.5 checkpoint，跨盘可用；不传则读 `config.json` 的当前模型。
- `--name` / `--data`：embedding 名（写 `models/embeddings/<name>.pt`）与数据集目录。
- `--vectors`：每 token 向量数（默认 1）；celebrity 风格短训用 4（或 8）。
- `--batch-size` / `--gradient-step`：有效 GA 夹到 `min(gradient-step, N // batch-size)`；
  短配方 `batch 3 + gradient-step N//3` 时 1 step = 1 epoch。
- `--steps` / `--lr`：`--lr` 支持分段写法 `"0.005:100, 0.0005:1000, 0.0001"`（见 `learn_schedule.py`）。
- `--template`：`subject.txt` 或 `subject_filewords.txt`（后者需要图片同名 `.txt` 标签）。
- `--latent-sampling`：`once`（默认，预编码一次）/ `deterministic`（JG 配方）。
- `--shuffle-tags` / `--tag-drop-out`：配合 `.txt` 标签使用，JG 配方 dropout 0.1。
- `--clip-grad-mode` / `--clip-grad-value`：长训配方可用 `norm 0.1`。
- `--image-every` / `--save-every`：存预览图和中间 `.pt` 的间隔；`--image-every 0` 关闭预览。
- `--sample "...":` 只出图不训练，配 `--sample-count`、`--sample-seed`、`--sample-out`。
- 训练中途想停：Ctrl+C 或停后台任务，已保存的中间 `.pt` 不受影响；
  最终文件只在训练正常结束时覆盖 `models/embeddings/<name>.pt`。
