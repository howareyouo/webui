@echo off

:: ============================================================
::  Embedding 训练专用启动器（参考 webui-user.bat）
::  用途：启动 A1111 并进入 Train 标签页训练 textual-inversion embedding。
::  相比日常出图，下面参数针对"训练"做了优化：
::   --opt-sdp-attention / --opt-split-attention / --opt-channelslast
::        内存高效注意力与通道后置，降低 UNet/CLIP 前反向的显存与耗时
::   --disable-nan-check
::        训练偶发 NaN 时不再直接中断整轮训练
::   --no-half-vae
::        预览图用 fp32 VAE，避免半精度 VAE 出黑图/花图
::   --no-hashing
::        跳过启动时的模型哈希计算，加快启动
::  PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
::        缓解显存碎片、减少 12G 显存上的 OOM（torch 2.7 支持）
::  如需更极致的数值稳定，可在下方追加 --no-half --precision full
::  （显存约翻倍，12G 显存训练 512 需谨慎）。
::  训练前请先关闭日常 webui，避免两个进程同时占用显存。
:: ============================================================

set PYTHON=
set GIT=
set VENV_DIR=%~dp0venv
set SAFETENSORS_FAST_GPU=1
set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
set ERROR_REPORTING=FALSE

set COMMANDLINE_ARGS=^
	--skip-version-check ^
	--skip-prepare-environment ^
	--disable-safe-unpickle ^
	--disable-nan-check ^
	--no-half-vae ^
	--opt-split-attention ^
	--opt-sdp-attention ^
	--opt-channelslast ^
	--xformers ^
	--no-hashing

call webui.bat
