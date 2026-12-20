import json
import os
import threading

from modules import paths

MAX_HISTORY = 20
HISTORY_FILE = os.path.join(paths.data_path, "tmp", "prompt_history.json")

_lock = threading.Lock()
_entries: list[dict] = []
_loaded = False


def _normalize_entry(item):
    if isinstance(item, str):
        prompt, negative_prompt = item, ""
        pinned = False
    elif isinstance(item, dict):
        prompt = item.get("prompt") or ""
        negative_prompt = item.get("negative_prompt") or ""
        pinned = bool(item.get("pinned", False))
    else:
        return None

    if not isinstance(prompt, str) or not isinstance(negative_prompt, str):
        return None
    if not prompt.strip() and not negative_prompt.strip():
        return None

    entry = {"prompt": prompt, "negative_prompt": negative_prompt}
    if pinned:
        entry["pinned"] = True
    return entry


def _load():
    global _loaded

    if _loaded:
        return

    _loaded = True

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return

    if not isinstance(data, list):
        return

    for item in data:
        entry = _normalize_entry(item)
        if entry is None or any(entry["prompt"] == existing["prompt"] for existing in _entries):
            continue
        _entries.append(entry)

    _trim()


def _save():
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as file:
            json.dump(_entries, file, ensure_ascii=False, indent=2)
    except OSError:
        pass


def _trim():
    while len(_entries) > MAX_HISTORY:
        for i in range(len(_entries) - 1, -1, -1):
            if not _entries[i].get("pinned"):
                _entries.pop(i)
                break
        else:
            break


def add_prompt(prompt, negative_prompt=""):
    entry = _normalize_entry({"prompt": prompt, "negative_prompt": negative_prompt})
    if entry is None:
        return

    with _lock:
        _load()

        existing = next((e for e in _entries if e["prompt"] == entry["prompt"]), None)
        if existing is not None and existing.get("pinned"):
            entry["pinned"] = True

        _entries[:] = [e for e in _entries if e["prompt"] != entry["prompt"]]
        _entries.insert(0, entry)
        _trim()
        _save()


def get_recent_entries() -> list[dict]:
    with _lock:
        _load()
        return [dict(entry) for entry in _entries]


def get_recent_prompts() -> list[str]:
    return [entry["prompt"] for entry in get_recent_entries()]


def delete_prompt(index: int):
    index = int(index)
    with _lock:
        _load()
        if 0 <= index < len(_entries):
            _entries.pop(index)
            _save()


def toggle_pin(index: int):
    index = int(index)
    with _lock:
        _load()
        if 0 <= index < len(_entries):
            if _entries[index].get("pinned"):
                _entries[index].pop("pinned", None)
            else:
                _entries[index]["pinned"] = True
            _save()
