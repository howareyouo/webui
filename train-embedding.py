"""Embedding 训练专用启动器（webui-user.py 的训练优化版）。

启动 A1111 并进入 Train 标签页训练 textual-inversion embedding。
相比日常出图，COMMANDLINE_ARGS / ENV 针对"训练"做了优化，详见下方注释。

用法：
    python train-embedding.py                 # 用下方参数启动
    python train-embedding.py --port 7861     # 追加/覆盖额外参数
    python train-embedding.py --skip-load-model-at-start   # 只验证启动

训练前请先关闭日常 webui，避免两个进程同时占用显存。
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / "venv"

# 训练优化参数：
#  - sdp/split/channelslast：内存高效注意力 + 通道后置，降低前反向显存与耗时
#  - disable-nan-check：训练偶发 NaN 不直接中断
#  - no-half-vae：预览图用 fp32 VAE，避免半精度黑图/花图
#  - no-hashing：跳过启动时模型哈希，加快启动
#  如需更极致数值稳定，可加 --no-half --precision full（显存约翻倍）。
COMMANDLINE_ARGS = [
    "--skip-version-check",
    "--skip-prepare-environment",
    "--disable-safe-unpickle",
    "--disable-nan-check",
    "--no-half-vae",
    "--opt-split-attention",
    "--opt-sdp-attention",
    "--opt-channelslast",
    "--xformers",
    "--no-hashing",
]

# 启动前设置的环境变量
ENV = {
    "SAFETENSORS_FAST_GPU": "1",
    # 缓解显存碎片、减少 12G 显存上的训练 OOM（torch 2.7 支持）
    "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
    "SD_WEBUI_RESTART": "tmp/restart",
    "ERROR_REPORTING": "FALSE",
}


def venv_python() -> Path | None:
    exe = "Scripts/python.exe" if os.name == "nt" else "bin/python"
    candidate = VENV_DIR / exe
    return candidate if candidate.exists() else None


def run_restart_loop(cmd: list[str], env: dict[str, str]) -> int:
    """webui.py 通过 tmp/restart 请求重启时，重新拉起进程。"""
    restart_flag = ROOT / "tmp" / "restart"
    while True:
        if restart_flag.exists():
            restart_flag.unlink(missing_ok=True)
        code = subprocess.call(cmd, cwd=str(ROOT), env=env)
        if not restart_flag.exists():
            return code


def main() -> int:
    env = dict(os.environ)
    env.update(ENV)
    (ROOT / "tmp").mkdir(exist_ok=True)

    python = venv_python()
    if python is None:
        python = Path(sys.executable)
        print(f"venv not found at {VENV_DIR}, using current interpreter: {python}")
    print(f"venv {python}")

    args = COMMANDLINE_ARGS + sys.argv[1:]
    cmd = [str(python), str(ROOT / "launch.py"), *args]
    print("args: " + " ".join(args))

    return run_restart_loop(cmd, env)


if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        code = 0
    if os.name == "nt" and code != 0:
        input("按回车键退出...")
    sys.exit(code)
