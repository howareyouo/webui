# Celebrity 高评价 embedding 训练方式（本地存档提炼）

这份文档独立整理 `models/embeddings/celebrity/` 里高评价 embedding 的训练方式，便于下次直接复用。
数据口径：

- 元数据来自存档里的 106 份 `.info`（Civitai 快照：点赞、下载、描述、底模、trainedWords）。
- 训练参数来自 83 个可读 `.pt`（实际 `torch.load` 读 `step` / `sd_checkpoint_name` /
  向量形状）和 20 个 `.safetensors`（读 `emb_params` 形状与范数）。
- **单向量范数** = `vec.norm() / sqrt(vec.shape[0])`，口径与 `embedding-training.md` 一致。
- 个别条目只有 `.info` 或 `.bin`（如 `ErinMoriarty2`、`AmberHeard1`、`AngourieRice1`），无法读到参数，未列入参数表。
- 完整训练流程、脚本参数、底模/CLIP skip 约束见 `embedding-training.md`；这里是配方库。

## 配方速查（按可复用性排序）

| 配方族 | 代表文件（赞 / 下载） | 规模 | 关键参数 | 单向量范数 | 适用场景 |
| --- | --- | --- | --- | --- | --- |
| **1. JG 短训** | `emwats0n`（644 / 15324） | 15 张、4 向量、130–150 步 | 原生 `v1-5-pruned-emaonly`、lr 0.004、batch 3、GA=1 epoch、`subject_filewords` + shuffle + tag drop 0.1、deterministic | 0.95–1.37 | 默认首选；本机 `krystal_jung_v15` 已验证同风格（无 captions 版） |
| **2. 短训高向量 / 更短步** | `NaomiScott`（68 / 584）、`Anany4P4nd3y`（29 / 389）、`*_HM-*` | 3–16 向量、129–150 步 | 同 JG 风格；向量数 8–16，步数维持 130–150 | 1.07–1.41 | 默认 4 向量不够像时优先试 8 向量短训 |
| **3. 4000 步 / 10 向量组** | `emiliaCl1`（84 / 843）、`emilyB3`（71 / 804） | 约 15–24 张、10 向量、4000 步 | 原生 `v1-5-pruned-emaonly`、稳定到 norm ≈ 7 | 6.67–7.20 | 需要比短训更强的身份绑定，且不介意长训 |
| **4. Subject 精修组** | `abrie_subject`（70 / 1146）、`scarjo_subject`（38 / 607） | 14–20 张 closeup、3 向量、4476–5433 步 | 高质量人脸 closeup、翻转+裁剪；`scarjo` 有完整 lr 分段、clip norm 0.1、batch1/GA4 | 6.28–6.81 | 只锁定少数底模、追求最大相似度 |
| **5. 长训单人配方** | `koh_amberheard`（589 / 6308）、`evagreen`（28 / 353）、`emmafuhrmann`（31 / 358） | 15–40 张、2–12 向量、1000–10999 步 | 参数公开的见下文；多数未记录 lr/batch | 2.35–11.22 | 短训身份不够，或想加翻转/多 epoch |
| **6. SoloTI 大向量** | `AnyaT_SoloTI`（72 / 771）、`EvaG_SoloTI`（26 / 192） | 6–38 向量、200–6000 步 | norm 低（短训 1.6–1.9），AnyaT 6000 步 norm 8.72 | 1.6–8.72 | 实验性，向量多、文件大，非首选 |
| **7. 高下载极端长训** | `w3day_14`（8337 下载）、`anada`（4178 下载） | 21 张、2–10 向量、3000–30000 步 | norm 12–28 | 12.16–28.04 | 仅作警示：高权重副作用明显，不建议照搬 |

## 1. JG 短训（当前最值得复刻的配方）

存档里的 JG 系（标题带 `(JG)` / `[JG]`，或描述写 “with these settings”）：

| 文件 | 人物 | 赞 / 下载 | 向量 | 步数 | 底模 | 范数 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 | 140 | v1-5-pruned-emaonly | 1.00 | 15 张图，JG 设置 |
| `j3nna0rt3ga` | Jenna Ortega [JG] | 186 / 2671 | 4 | 134 | v1-5-pruned-emaonly | 1.01 | 15 张；换掉 6 张后重训，称旧版微笑时不像 |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 | 129 | v1-5-pruned-emaonly | 1.06 | 15 张，JG 设置 |
| `emst0ne` | Emma Stone | 68 / 609 | 8 | 134 | v1-5-pruned-emaonly | 1.05 | 15 张；8 向量样本 |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 | 134 | v1-5-pruned | 1.37 | 8 向量样本，换 pruned 底模 |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 | 119 | v1-5-pruned-emaonly | 1.02 | 15 张；120 步版 |
| `mbe11ucci_130` | Monica Bellucci (JG) | — / 141 | 4 | 129 | v1-5-pruned-emaonly | 1.05 | 130 步版，作者称脸更显老 → 中间检查点要挑 |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 | 1000 | v1-5-pruned-emaonly | 3.41 | 18 张，同一套 “usual settings” 放大 |
| `jenn0rtega` | Jenna Ortega [JG] | 19 / 484 | 4 | 134 | v1-5-pruned-emaonly | 0.95 | 同 `j3nna0rt3ga` 的另一版本 |

公开设置（作者链接的 “these settings”，本地固化见 `embedding-training.md` “JG 系作者公开设置”）：

- `lr 0.004` 常数、Gradient clipping disabled、batch size 3、有效 GA = 1 epoch（15 张 → GA 5，24 张 → GA 8）、512×512、140–160 步。
- 模板：`subject_filewords.txt`（原版 `custom_subject_filewords.txt`）+ 开启 shuffle tags + tag dropout 0.1。
- `latent sampling = deterministic`，每 10 步存 `.pt` 和预览；clip skip 1；底模 `v1-5-pruned-emaonly`。
- 本机可复用命令（无 captions 的已验证版，24 张）：

```bash
venv/Scripts/python.exe -u tools/train_embedding.py \
    --name person_name --data train/person --vectors 4 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 150 --lr 0.004 \
    --template subject.txt --latent-sampling deterministic \
    --save-every 15 --image-every 0 --log-dir textual_inversion/person_jg
```

每张图有同名 `.txt`（只写非身份属性）时再把模板换成
`--template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1`；15 张数据集把
`--gradient-step` 改成 5（A1111 会夹到 `min(GA, N // batch_size)`）。

数据侧可复用经验：

- `j3nna0rt3ga` 是换掉 6 张不理想图后重训才满意；`mbe11ucci` 120 → 130 步就出现“更显老”的差异。
  短训务必每 10–25 步存检查点并逐份对比。
- 范数 1.0–1.4 是正常区间，不能靠范数判断好坏。

## 2. 短训高向量 / 更短步

| 文件 | 赞 / 下载 | 向量 | 步数 | 底模 | 范数 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| `NaomiScott` | 68 / 584 | 16 | 149 | v1-5-pruned-emaonly | 1.36 | 高向量短训样本 |
| `Anany4P4nd3y` | 29 / 389 | 3 | 129 | v1-5-pruned | 1.07 | 129 步即可 |
| `El1z4b3thOls3n` | 25 / 196 | 8 | 元数据标题 `HM-140` | v1-5-pruned | 1.23 | safetensors；描述 “trained against Base Models_v1-5-pruned” |
| `Ell4Purn3ll` | 19 / 153 | 8 | 标题 `HM-131` | v1-5-pruned | 1.41 | 同上 |
| `Ev4Gr33n_HM` | 5 / 23 | 8 | 标题 `HM-136` | v1-5-pruned | 1.43 | 同上 |
| `KiernanSh1pka` | 22 / 218 | 12 | 标题 `HM-145` | v1-5-pruned-emaonly | 1.12 | 同上 |

可复用结论：8 向量 + ~135 步与 4 向量 + 150 步同属一组；若 4 向量不够像，先试
`--vectors 8 --steps 150` 而不是直接拉长到 4000 步。`NaomiScott` 的 16 向量 149 步也成立，
但向量越多越容易把提示词权重放大，出图权重从 0.5–0.7 起试。

## 3. 4000 步 / 10 向量组

同一批作者/系列风格，4000 步 + 10 向量，底模全部 `v1-5-pruned-emaonly`，范数高度集中在 6.7–7.2：

| 文件 | 人物 | 赞 / 下载 | 向量 | 步数 | 范数 |
| --- | --- | --- | --- | --- | --- |
| `emiliaCl1` | Emilia Clarke | 84 / 843 | 10 | 4000 | 7.08 |
| `emilyB3` | Emily Blunt | 71 / 804 | 10 | 4000 | 7.00 |
| `jessicaAlb` | Jessica Alba | 69 / 891 | 10 | 4000 | 6.97 |
| `emmaSto1` | Emma Stone | 37 / 454 | 10 | 4000 | 7.20 |
| `naomiSco1` | Naomi Scott | 36 / 413 | 10 | 4000 | 6.67 |
| `SamaraWeaving1` | Samara Weaving | 30 / 391 | 10 | 4000 | 7.08 |
| `evagr33n` | Eva Green | 52 / 735 | 8 | 4000 | 7.01 |
| `elizaD1` | Eliza Dushku | 35 / 568 | 6 | 4000 | 6.99 |

存档没有记录这组的 lr / batch / 数据量（只有 `.pt` 参数）。可复用起点（lr 0.003 为推断值，
需观察中间检查点）：

```bash
venv/Scripts/python.exe -u tools/train_embedding.py \
    --name person_name_4k --data train/person --vectors 10 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 3 --gradient-step 8 --steps 4000 --lr 0.003 \
    --template subject_filewords.txt --shuffle-tags --tag-drop-out 0.1 \
    --latent-sampling deterministic \
    --save-every 250 --image-every 0 --log-dir textual_inversion/person_4k
```

预期：训练结束单向量范数 ≈ 7；提示词权重不要直接上 1.0，先 0.5–0.8。

## 4. Subject 精修组（细节公开最完整）

| 文件 | 人物 | 赞 / 下载 | 向量 / 步数 | 底模 | 范数 | 公开设置 |
| --- | --- | --- | --- | --- | --- | --- |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3×768 / 4476 | v1-5-pruned-emaonly | 6.81 | 高质量人脸 closeup，翻转并裁剪后训练；作者给出平均向量 strength 0.1996 / magnitude 3.9791 |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3×1024 / 5433 | SD2.1 `v2-1_512-nonema-pruned` | 6.28 | 14 张图；lr `0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001`；Gradient Clip `norm 0.1`；batch 1、GA 4；平均 strength 0.1579 / magnitude 2.7207 |
| `anada2` | Ana de Armas | — / 870 | 5×1024 / 2999 | SD2.1 768 `v2-1_768-ema` | 8.24 | 20 张图；batch size 10、GA 2；lr `0.05:10, 0.02:20, 0.01:60, 0.005:200, 0.002:500, 0.001:3000, 0.0005` |

可复用点：

- 数据集：只取高质量人脸 closeup，水平翻转 + 裁剪（把图翻倍后，`emmafuhrmann` 也用了 15 张+15 翻转）。
- 参数：3 向量；batch 1 / GA 4；分段 lr；梯度裁剪 norm 0.1；5000 步量级；每 500 步存检查点。
- 本机映射命令（把 `scarjo_subject` 的公开设置套到原生 SD1.5 上，**未在本机实测**）：

```bash
venv/Scripts/python.exe -u tools/train_embedding.py \
    --name person_name_subject --data train/person --vectors 3 \
    --ckpt models/Stable-diffusion/v1-5-pruned-emaonly.safetensors \
    --batch-size 1 --gradient-step 4 \
    --lr "0.05:10, 0.001:35, 0.005:1000, 0.001:2500, 0.0005:5000, 0.0001" \
    --clip-grad-mode norm --clip-grad-value 0.1 \
    --steps 5000 --template subject.txt --latent-sampling deterministic \
    --save-every 500 --image-every 0 --log-dir textual_inversion/person_subject
```

- `scarjo_subject` / `anada2` 是 1024 维的 SD2.1 embedding，不能用在 SD1.5 底模上；
  本机脚本只验证过 SD1.5，SD2.1 需要对应底模（`--ckpt` 指向 SD2.1 模型）和 1024 维验证，另行评估。
- `abrie_subject` 的 “Average vector strength 0.1996” 对应 `vec/|vec|` 的平均值，
  和提示词里的 `(name:0.2)` 权重同口径，可直接借作权重起点。

## 5. 长训 / 中长训单人配方

### 5.1 高赞长训（多数未记录 lr/batch）

| 文件 | 人物 | 赞 / 下载 | 向量 | 步数 | 底模 | 范数 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 | 8000 | sd-v1-5-pruned-emaonly | 11.22 | 本地最高赞长训，无描述 |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 | 2749 | sd-v1-5-pruned-emaonly | 6.30 | `koh_` 系列 |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 | 2999 | v1-5-pruned | 5.80 | 高赞长训，无描述 |
| `emmastone` | Emma Stone | 369 / 4291 | 2 | 7499 | sd-v1-4 | 7.07 | 2 向量老长训 |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 | 1000 | v1-5-pruned-emaonly | 2.35 | 18 张，“my usual settings” |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 | 10999 | v1-5-pruned | 9.40 | 11000 步，v1.2 |
| `robbie3` | Margot Robbie | 130 / 1533 | 6 | 3001 | v1-5-pruned-emaonly | 7.12 | — |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 | 4200 | v1-5-pruned | 6.13 | 18 张 |
| `beccaf` | Rebecca Ferguson | 75 / 771 | 6 | 3299 | v1-5-pruned-emaonly | 6.89 | — |
| `SamaraWeaving` | Samara Weaving | 70 / 732 | 3 | 4699 | sd-v1-4 | 6.79 | — |
| `sydn3ysw33n3y` | Sydney Sweeney | 69 / 848 | 5 | 3000 | v1-5-pruned | 7.08 | — |
| `Amanda_Seyfried` | Amanda Seyfried | 63 / 747 | 26 | 3001 | v1-5-pruned-emaonly | 6.99 | 大向量长训 |
| `Chz_EllaP` | Ella Purnell | 45 / 509 | 7 | 2000 | v1-5-pruned-emaonly | 10.19 | 偏高范数 |
| `malgillander` | Gillian Anderson | 41 / 824 | 8 | 999 | v1-5-pruned | 6.87 | — |
| `evagreen` | Eva Green | 28 / 353 | 2 | 4179 | v1-5-pruned-emaonly | 7.74 | **40 张、lr 0.005、batch 1、GA 1** |
| `elizadushku` | Eliza Dushku | 24 / 348 | 2 | 1779 | v1-5-pruned-emaonly | 3.93 | **40 张、1780 步** |
| `Eiza_Gonzalez` | Eiza Gonzalez | 20 / 217 | 6 | 1999 | v1-5-pruned-emaonly | 6.94 | — |
| `Margot_Robbie_512` | Margot Robbie | 21 / 218 | 8 | 9899 | v1-5-pruned-emaonly | 13.02 | 高范数长训 |

### 5.2 公开了数据量 / GA / lr 的中短训

| 文件 | 赞 / 下载 | 数据量 | 向量 / 步数 | 记录到的设置 | 范数 |
| --- | --- | --- | --- | --- | --- |
| `jenniferc` | 33 / 359 | 24 张 | 4 / 1675 | GA 6 | 3.97 |
| `emmafuhrmann` | 31 / 358 | 15 张 + 15 翻转 | 2 / 3419 | 114 epochs（30 张 × 114 ≈ 3420 步 → batch 1 / GA 1） | 5.81 |
| `salmah` | — / 159 | 更多 epochs | 4 / 1859 | GA 6 | 4.14 |
| `elizad` | 16 / 201 | 12 张 | 4 / 4595 | GA 10；lr `0.004:2400, 0.002…`（描述截断） | 4.57 |
| `nicolekid` | 12 / 112 | 40 张 | 5 / 367 | GA 10 | 1.89 |
| `alisonb` | 9 / 113 | 30 张 | 5 / 249 | GA 15 | 1.03 |
| `evagreen0` | 1 / 22 | 30 张 | 5 / 589 | GA 15、lr 0.004 | 2.51 |
| `p4risa` | — / 204 | 写实 + 50% SFW | 6 / 499 | 500 步 | 9.08 |

可复用结论：

- 大 GA（6–15）配小图集（12–40 张）能在 250–1800 步内出低范数可用文件；`jenniferc`
  （24 张、GA 6、1675 步、norm 3.97）介于短训和长训之间。
- 翻转图是常见数据增强（`emmafuhrmann` 15+15、`abrie_subject` flipped+cropped）；
  本机脚本不自动翻转，需要在数据集准备阶段把翻转副本单独存成文件。
- `s4lm4h4y3kv2` 明确写 “Changed the Clip Skip from 2 to 1, added more pictures”，
  与 `embedding-training.md` 的 clip skip 1 结论一致。

## 6. SoloTI 大向量组

| 文件 | 格式 | 人物 | 赞 / 下载 | 向量 | 步数 | 底模 | 范数 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `AnyaT_SoloTI` | `.pt` + `.safetensors` | Anya Taylor-Joy | 72 / 771 | 38 | 6000 | v1-5-pruned-emaonly | 8.72 |
| `EvaG_SoloTI` | `.pt` | Eva Green | 26 / 192 | 19 | 200 | v1-5-pruned-emaonly | 1.73 |
| `SaoirseR_SoloTI` | `.pt` | Saoirse Ronan | 9 / 150 | 38 | 200 | v1-5-pruned-emaonly | 1.75 |
| `EmmaS_SoloTI` | `.safetensors` | Emma Stone | 38 / 474 | 38 | — | — | 1.80 |
| `ChloeGM_SoloTI` | `.safetensors` | Chloe Grace Moretz | 59 / 524 | 19 | — | — | 1.73 |
| `ErinM_SoloTI` | `.safetensors` | Erin Moriarty | 67 / 689 | 6 | — | — | 1.86 |
| `DakotaJ_SoloTI` | `.safetensors` | Dakota Johnson | 22 / 309 | 8 | — | — | 1.74 |
| `EllaP_SoloTI` | `.safetensors` | Ella Purnell | 14 / 121 | 13 | — | — | 1.71 |
| `MargaretQ_SoloTI` / `MiriamL_SoloTI` | `.safetensors` | — | 6 / 27、21 / 200 | 19 | — | — | 1.78 / 1.74 |
| `KatherynW_SoloTI` / `MillaJ_SoloTI` / `NataliaD_SoloTI` | `.safetensors` | — | 40 / 311 等 | 13 | — | — | 1.60–1.78 |

可复用点：SoloTI 系短训（200 步）即使 19–38 向量，范数也只在 1.6–1.9；`AnyaT_SoloTI`
拉到 6000 步才到 8.72。A1111 的向量数上限为 75（`modules/ui.py` 的 `train_nvpt`），
本脚本 `--vectors` 也能传 38；但大向量数属于实验性质、文件更大，不建议作为默认路线。

## 7. 高下载 / 极端长训（警示，不作默认推荐）

| 文件 | 下载 | 赞 | 向量 | 步数 | 底模 | 范数 | 备注 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `w3day_14` | 8337 | — | 10 | 5000 | sd-v1-4 | 23.62 | 21 张，Vector 10，1.4 |
| `AnaDeArm` | 5966 | — | 2 | 3999 | model | 12.16 | — |
| `anada` | 4178 | — | 4 | 30000 | v1-5-pruned | 23.50 | 30000 步！ |
| `anada_emb` | 3121 | — | 8 | 7249 | sd-v1-5-pruned-emaonly | 7.82 | base version |
| `GITSKrystenR` | 2665 | — | 2 | 1000 | sd-v1-4 | 1.79 | — |
| `w3day_15` | 1613 | — | 10 | 5000 | sd-v1-5-pruned | 28.04 | 1.5 checkpoint |
| `w3day_15_light` / `w3day_14_light` | 705 / 437 | — | 2 | 5000 | v1-5-pruned / sd-v1-4 | 24.87 / 22.36 | 2 向量版，范数仍 22+ |
| `anadma1` | 1091 | — | 6 | 4000 | v1-5-pruned-emaonly | 6.84 | — |
| `JennaOrtege` | 401 | — | 9 | 1199 | model | 27.20 | — |
| `JennaOrtegeV2` | 352 | — | 1 | 19999 | v1-5-pruned | 8.29 | 单向量 20000 步 |
| `scuxfi_h` | 669 | 72 | 5 | 250 | v1-5-pruned | 5.04 | 短训高范数异常样本 |

这些高下载文件的 common pattern 是：**高范数（10–28）或超长步数**，说明存在对强绑定/特定底模的
偏好，但范数过高会带来提示词污染、跨底模变差、权重必须压很低等问题。除非短训/中长训不够用，
否则不要照搬；若要复现，先按 3/10 向量、原生 base、1000–4000 步起步并每 250 步对比。

## 高评价 `.pt` 完整档案（赞 ≥ 20 或下载 ≥ 500，按赞/下载排序）

| 文件 | 人物 | 赞 / 下载 | 向量×步数 | 底模 | 范数 | 配方 |
| --- | --- | --- | --- | --- | --- | --- |
| `emwats0n` | Emma Watson (JG) | 644 / 15324 | 4 / 140 | v1-5-pruned-emaonly | 1.00 | JG 短训（15 张） |
| `koh_amberheard` | Amber Heard | 589 / 6308 | 10 / 8000 | sd-v1-5-pruned-emaonly | 11.22 | 长训 |
| `eliol69` | Elizabeth Olsen | 503 / 4759 | 12 / 2999 | v1-5-pruned | 5.80 | 长训 |
| `emmastone` | Emma Stone | 369 / 4291 | 2 / 7499 | sd-v1-4 | 7.07 | 老长训 |
| `koh_pokimane` | Pokimane | 361 / 4581 | 10 / 2749 | sd-v1-5-pruned-emaonly | 6.30 | koh_ 长训 |
| `p3cruz` | Penelope Cruz | 297 / 2739 | 2 / 1000 | v1-5-pruned-emaonly | 2.35 | 18 张 usual settings |
| `macfoyv12` | Mackenzie Foy | 220 / 2355 | 7 / 10999 | v1-5-pruned | 9.40 | 长训 v1.2 |
| `j3nna0rt3ga` | Jenna Ortega | 186 / 2671 | 4 / 134 | v1-5-pruned-emaonly | 1.01 | JG 短训（换 6 张重训） |
| `gg4d0t` | Gal Gadot | 175 / 2130 | 4 / 129 | v1-5-pruned-emaonly | 1.06 | JG 短训 |
| `amberheard` | Amber Heard | 139 / 1271 | 3 / 5299 | sd-v1-4 | 6.97 | 长训 |
| `robbie3` | Margot Robbie | 130 / 1533 | 6 / 3001 | v1-5-pruned-emaonly | 7.12 | 中长训 |
| `m3w1nst34d` | Mary Elizabeth Winstead | 129 / 1306 | 2 / 4200 | v1-5-pruned | 6.13 | 18 张 |
| `alyd3bc4r` | Alycia Debnam-Carey (JG) | 84 / 850 | 5 / 1000 | v1-5-pruned-emaonly | 3.41 | JG 风格 18 张 ×1000 步 |
| `emiliaCl1` | Emilia Clarke | 84 / 843 | 10 / 4000 | v1-5-pruned-emaonly | 7.08 | 4000 步组 |
| `beccaf` | Rebecca Ferguson | 75 / 771 | 6 / 3299 | v1-5-pruned-emaonly | 6.89 | 中长训 |
| `AnyaT_SoloTI` | Anya Taylor-Joy | 72 / 771 | 38 / 6000 | v1-5-pruned-emaonly | 8.72 | SoloTI |
| `scuxfi_h` | Dana Scully | 72 / 669 | 5 / 250 | v1-5-pruned | 5.04 | 短训高范数例外 |
| `emilyB3` | Emily Blunt | 71 / 804 | 10 / 4000 | v1-5-pruned-emaonly | 7.00 | 4000 步组 |
| `abrie_subject` | Alison Brie | 70 / 1146 | 3 / 4476 | v1-5-pruned-emaonly | 6.81 | Subject 精修（closeup+翻转裁剪） |
| `SamaraWeaving` | Samara Weaving | 70 / 732 | 3 / 4699 | sd-v1-4 | 6.79 | 中长训 |
| `jessicaAlb` | Jessica Alba | 69 / 891 | 10 / 4000 | v1-5-pruned-emaonly | 6.97 | 4000 步组 |
| `sydn3ysw33n3y` | Sydney Sweeney | 69 / 848 | 5 / 3000 | v1-5-pruned | 7.08 | 中长训 |
| `emst0ne` | Emma Stone | 68 / 609 | 8 / 134 | v1-5-pruned-emaonly | 1.05 | JG 短训（8 向量） |
| `NaomiScott` | Naomi Scott | 68 / 584 | 16 / 149 | v1-5-pruned-emaonly | 1.36 | 短训高向量 |
| `Amanda_Seyfried` | Amanda Seyfried | 63 / 747 | 26 / 3001 | v1-5-pruned-emaonly | 6.99 | 大向量长训 |
| `evagr33n` | Eva Green | 52 / 735 | 8 / 4000 | v1-5-pruned-emaonly | 7.01 | 4000 步组 |
| `Chz_EllaP` | Ella Purnell | 45 / 509 | 7 / 2000 | v1-5-pruned-emaonly | 10.19 | 中长训高范数 |
| `malgillander` | Gillian Anderson | 41 / 824 | 8 / 999 | v1-5-pruned | 6.87 | 中长训 |
| `emm4St0n3` | Emma Stone | 41 / 433 | 8 / 134 | v1-5-pruned | 1.37 | JG 短训（8 向量 pruned） |
| `scarjo_subject` | Scarlett Johansson | 38 / 607 | 3 / 5433 | v2-1_512-nonema-pruned | 6.28 | Subject 精修（SD2.1，完整设置） |
| `emmaSto1` | Emma Stone | 37 / 454 | 10 / 4000 | v1-5-pruned-emaonly | 7.20 | 4000 步组 |
| `naomiSco1` | Naomi Scott | 36 / 413 | 10 / 4000 | v1-5-pruned-emaonly | 6.67 | 4000 步组 |
| `elizaD1` | Eliza Dushku | 35 / 568 | 6 / 4000 | v1-5-pruned-emaonly | 6.99 | 4000 步组 |
| `jenniferc` | Jennifer Connelly | 33 / 359 | 4 / 1675 | v1-5-pruned-emaonly | 3.97 | 24 张 GA 6 |
| `vfarmiga` | Vera Farmiga | 31 / 377 | 3 / 999 | model | 7.10 | 中长训 |
| `emmafuhrmann` | Emma Fuhrmann | 31 / 358 | 2 / 3419 | v1-5-pruned-emaonly | 5.81 | 15 张 + 15 翻转，114 epoch |
| `SamaraWeaving1` | Samara Weaving | 30 / 391 | 10 / 4000 | v1-5-pruned-emaonly | 7.08 | 4000 步组 |
| `Anany4P4nd3y` | Ananya Panday | 29 / 389 | 3 / 129 | v1-5-pruned | 1.07 | 超短训 |
| `Taylo_Swift` | Taylor Swift | 28 / 410 | 5 / 4899 | v1-5-pruned-emaonly | 2.59 | 中长训低范数 |
| `evagreen` | Eva Green | 28 / 353 | 2 / 4179 | v1-5-pruned-emaonly | 7.74 | 40 张、lr 0.005、batch1/GA1 |
| `EvaG_SoloTI` | Eva Green | 26 / 192 | 19 / 200 | v1-5-pruned-emaonly | 1.73 | SoloTI |
| `El1z4b3thOls3n` | Elizabeth Olsen | 25 / 196 | 8 / ~140 | v1-5-pruned | 1.23 | `_HM-140` 短训 |
| `elizadushku` | Eliza Dushku | 24 / 348 | 2 / 1779 | v1-5-pruned-emaonly | 3.93 | 40 张、1780 步 |
| `ElizaDchzVb` | Eliza Dushku | 23 / 80 | 5 / 1800 | v1-5-pruned-emaonly | 10.21 | 中长训高范数 |
| `KiernanSh1pka` | Kiernan Shipka | 22 / 218 | 12 / ~145 | v1-5-pruned-emaonly | 1.12 | `_HM-145` 短训 |
| `Margot_Robbie_512` | Margot Robbie | 21 / 218 | 8 / 9899 | v1-5-pruned-emaonly | 13.02 | 高范数长训 |
| `Eiza_Gonzalez` | Eiza Gonzalez | 20 / 217 | 6 / 1999 | v1-5-pruned-emaonly | 6.94 | 中长训 |
| `w3day_14` | Jenna Ortega (Wednesday) | — / 8337 | 10 / 5000 | sd-v1-4 | 23.62 | 21 张，极端范数 |
| `AnaDeArm` | Ana de Armas | — / 5966 | 2 / 3999 | model | 12.16 | 高下载高范数 |
| `anada` | Ana de Armas | — / 4178 | 4 / 30000 | v1-5-pruned | 23.50 | 30000 步 |
| `anada_emb` | Ana de Armas | — / 3121 | 8 / 7249 | sd-v1-5-pruned-emaonly | 7.82 | 7249 步 |
| `GITSKrystenR` | Krysten Ritter | — / 2665 | 2 / 1000 | sd-v1-4 | 1.79 | 中短训 |
| `mbe11ucci` | Monica Bellucci (JG) | — / 2274 | 4 / 119 | v1-5-pruned-emaonly | 1.02 | JG 短训（15 张） |
| `w3day_15` | Jenna Ortega (Wednesday) | — / 1613 | 10 / 5000 | sd-v1-5-pruned | 28.04 | 21 张，极端范数 |
| `s4lm4h4y3kv2` | Salma Hayek 90s | — / 1385 | 5 / 3000 | v1-5-pruned | 6.85 | clip skip 2→1，补图重训 |
| `anadma1` | Ana de Armas | — / 1091 | 6 / 4000 | v1-5-pruned-emaonly | 6.84 | 中长训 |
| `anada2` | Ana de Armas | — / 870 | 5 / 2999 | v2-1_768-ema-pruned | 8.24 | SD2.1，20 图 batch10 GA2 |
| `w3day_15_light` | Jenna Ortega (Wednesday) | — / 705 | 2 / 5000 | sd-v1-5-pruned | 24.87 | 2 向量极端范数 |
| `p4risa` | Persian Parisa | — / 204 | 6 / 499 | v1-5-pruned-emaonly | 9.08 | 500 步高范数 |

## 选型建议（下次训练怎么用这份文档）

1. 新人物先按 `embedding-training.md` 的默认配方（JG 短训：24 张、4 向量、150 步、原生 base）。
   存档 20 个短训高赞条目全部落在 4–8 向量、130–150 步、15 张图、norm 1.0–1.4。
2. 短训脸不够像：先加向量到 8（`--vectors 8`，仍 150 步），再考虑 4000 步 / 10 向量组，
   最后才是 1000–11000 步长训。
3. 数据收益大于调参：高质量 closeup、翻转/裁剪（`abrie_subject`、`emmafuhrmann`）、
   换掉不理想的图（`j3nna0rt3ga`）都由存档直接印证。
4. 训练中每 10–25 步存款，逐份看；`mbe11ucci` 120 vs 130 步、v15 25→150 步都说明中间步差异明显。
5. clip skip 统一 1、底模优先原生 `v1-5-pruned-emaonly`；SD2.1 的 1024 维配方不要混到 SD1.5。
6. 高范数（>10）和超长步数（>10000）只作参考，先确认自己需要的身份强度与权重容忍度。
