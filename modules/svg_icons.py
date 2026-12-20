import os

from modules import paths

ICON_DIR = os.path.join(paths.script_path, "html", "svg-icons")

# Maps the emoji once used as ToolButton labels to the svg name in html/svg-icons/.
SYMBOL_TO_ICON = {
    "\U0001f3b2\ufe0f": "random",       # 🎲️
    "\u267b\ufe0f": "reuse",             # ♻️
    "\u2199\ufe0f": "paste",             # ↙
    "\U0001f504": "refresh",             # 🔄
    "\U0001f4be": "save",                # 💾
    "\U0001f4cb": "apply_style",         # 📋
    "\U0001f5d1\ufe0f": "clear_prompt",  # 🗑️
    "\U0001F3B4": "extra_networks",      # 🎴
    "\U000021C5": "switch_values",       # ⇅
    "\U0001F300": "restore_progress",    # 🌀
    "\U0001F4D0": "detect_image_size",   # 📐
    "\U0001f552": "prompt_history",      # 🕒
    "\U0001f58c\uFE0F": "edit_styles",   # 🖌️
    "\U0001f4dd": "copy",                # 📝
    "\U0001f4c2": "folder",              # 📂
    "\U0001f5c3\ufe0f": "save_zip",      # 🗃️
    "\U0001f5bc\ufe0f": "send_to_img2img",  # 🖼️
    "\U0001f3a8\ufe0f": "send_to_inpaint",  # 🎨️
    "\u2728": "upscale",                 # ✨
    "\U0001f4ce": "interrogate",         # 📎
    "\U0001f4e6": "deepbooru",           # 📦
    "\U0001f4d2": "fill_values",         # 📒
    "\u2934": "toss_up",                  # ⇴ (ControlNet toss-up)
    "\u21c4": "mirror",                   # ⇄
    "\U0001f4f7": "camera",              # 📷
    "\U0001f4a5": "trigger",             # 💥
}

_cache: dict[str, str] = {}
_webpath_cache: dict[str, str] = {}


def get(name: str) -> str:
    if name not in _cache:
        path = os.path.join(ICON_DIR, f"{name}.svg")
        try:
            with open(path, "r", encoding="utf-8") as file:
                _cache[name] = file.read()
        except OSError:
            _cache[name] = ""
    return _cache[name]


def icon_for_symbol(symbol: str):
    """Return the svg name for a ToolButton emoji label, or None if unmapped."""
    return SYMBOL_TO_ICON.get(symbol)


def url(name: str) -> str:
    """Return the static URL of an icon file for use in CSS mask-image."""
    if name not in _webpath_cache:
        _webpath_cache[name] = f"./file=html/svg-icons/{name}.svg"
    return _webpath_cache[name]
