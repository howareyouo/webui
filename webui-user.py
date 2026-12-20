"""webui-user.bat 的 Python 等价实现。

用法：
    python webui-user.py            # 使用 COMMANDLINE_ARGS 中定义的参数启动
    python webui-user.py --foo bar  # 追加/覆盖额外命令行参数

如需长期配置，可直接修改下方常量，或改用 webui.settings.py
（在 webui.settings.bat 位置）。
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / "venv"

COMMANDLINE_ARGS = [
    "--skip-version-check",
    "--skip-prepare-environment",
    "--disable-nan-check",
    "--disable-safe-unpickle",
    "--opt-split-attention",
    "--opt-sdp-attention",
    "--opt-channelslast",
    "--xformers",
    "--compile-unet",
]

# 启动前设置的环境变量
ENV = {
    "SAFETENSORS_FAST_GPU": "1",
    "SD_WEBUI_RESTART": "tmp/restart",
    "ERROR_REPORTING": "FALSE",
    "ACCELERATE": "False", # 设为 "True" 时通过 accelerate 启动，仅多 GPU 分布式训练有用，日常出图无加速效果，保持 "False" 即可
}


def settings_file() -> Path:
    return ROOT / "webui.settings.py"


def load_settings() -> None:
    """加载 webui.settings.py（若存在），覆盖 VENV_DIR / COMMANDLINE_ARGS / ENV。"""
    path = settings_file()
    if not path.exists():
        return
    global VENV_DIR, COMMANDLINE_ARGS, ENV
    scope: dict = {}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), scope)
    for name in ("VENV_DIR", "COMMANDLINE_ARGS", "ENV"):
        if name in scope:
            globals()[name] = scope[name]


def venv_python() -> Path | None:
    exe = "Scripts/python.exe" if os.name == "nt" else "bin/python"
    candidate = VENV_DIR / exe
    return candidate if candidate.exists() else None


def run_restart_loop(cmd: list[str], env: dict[str, str]) -> int:
    """webui.py 通过 tmp/restart 请求重启时，重新拉起进程。"""
    restart_flag = ROOT / "tmp" / "restart"
    code = 0
    while True:
        if restart_flag.exists():
            restart_flag.unlink(missing_ok=True)
        code = subprocess.call(cmd, cwd=str(ROOT), env=env)
        if not restart_flag.exists():
            return code


def main() -> int:
    load_settings()

    env = dict(os.environ)
    env.update(ENV)
    (ROOT / "tmp").mkdir(exist_ok=True)

    python = venv_python()
    if python is None:
        python = Path(sys.executable)
        print(f"未找到虚拟环境 {VENV_DIR}，改用当前解释器 {python}")
    print(f"venv {python}")

    args = COMMANDLINE_ARGS + sys.argv[1:]
    cmd = [str(python), str(ROOT / "launch.py"), *args]

    if env.get("ACCELERATE") == "True" and os.name == "nt":
        accelerate = VENV_DIR / "Scripts" / "accelerate.exe"
        if accelerate.exists():
            print("Accelerating")
            cmd = [
                str(accelerate),
                "launch",
                "--num_cpu_threads_per_process=6",
                str(ROOT / "launch.py"),
                *args,
            ]

    return run_restart_loop(cmd, env)


if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        code = 0
    if os.name == "nt" and code != 0:
        input("按回车键退出...")
    sys.exit(code)
