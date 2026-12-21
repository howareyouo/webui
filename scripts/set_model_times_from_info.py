"""Set .safetensors file timestamps from same-named civitai .info files.

createdAt -> file creation time, updatedAt -> file modification time.
Usage:
    python scripts/set_model_times_from_info.py [--dry-run] [ROOT ...]
Default ROOT is models/Stable-diffusion under the repository.
"""

import argparse
import ctypes
import json
import os
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    CreateFileW = kernel32.CreateFileW
    CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    CreateFileW.restype = wintypes.HANDLE
    SetFileTime = kernel32.SetFileTime
    SetFileTime.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME), ctypes.POINTER(wintypes.FILETIME)]
    SetFileTime.restype = wintypes.BOOL
    CloseHandle = kernel32.CloseHandle
    CloseHandle.argtypes = [wintypes.HANDLE]
    CloseHandle.restype = wintypes.BOOL

    FILE_WRITE_ATTRIBUTES = 0x0100
    FILE_SHARE_ALL = 0x1 | 0x2 | 0x4
    OPEN_EXISTING = 3
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def parse_timestamp(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def set_file_times(path, created_ts, modified_ts):
    if sys.platform == "win32":
        handle = CreateFileW(path, FILE_WRITE_ATTRIBUTES, FILE_SHARE_ALL, None, OPEN_EXISTING, 0, None)
        if handle == INVALID_HANDLE_VALUE:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            def to_filetime(ts):
                ticks = int(round((ts + 11644473600) * 10_000_000))
                return wintypes.FILETIME(ticks & 0xFFFFFFFF, ticks >> 32)

            created = to_filetime(created_ts)
            modified = to_filetime(modified_ts)
            if not SetFileTime(handle, ctypes.byref(created), None, ctypes.byref(modified)):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            CloseHandle(handle)
    else:
        os.utime(path, (modified_ts, modified_ts))


def process(root, dry_run):
    updated = 0
    skipped = []
    failed = []

    for dirpath, _, filenames in os.walk(root, followlinks=True):
        for filename in filenames:
            if not filename.lower().endswith(".safetensors"):
                continue

            model_path = os.path.join(dirpath, filename)
            info_path = os.path.splitext(model_path)[0] + ".info"

            try:
                with open(info_path, "r", encoding="utf-8") as f:
                    info = json.load(f)
            except (OSError, ValueError) as e:
                skipped.append((model_path, f"info unreadable: {e}"))
                continue

            created = parse_timestamp(info.get("createdAt")) if isinstance(info, dict) else None
            modified = parse_timestamp(info.get("updatedAt")) if isinstance(info, dict) else None
            if created is None or modified is None:
                skipped.append((model_path, "missing createdAt/updatedAt"))
                continue

            if dry_run:
                print(f"WOULD UPDATE {model_path}")
                updated += 1
                continue

            try:
                set_file_times(model_path, created, modified)
                updated += 1
            except OSError as e:
                failed.append((model_path, str(e)))

    return updated, skipped, failed


def main():
    default_root = Path(__file__).resolve().parent.parent / "models" / "Stable-diffusion"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="*", help=f"Model directories (default: {default_root})")
    parser.add_argument("--dry-run", action="store_true", help="Only list what would be updated")
    args = parser.parse_args()
    roots = args.roots or [str(default_root)]

    total_updated = 0
    total_skipped = []
    total_failed = []

    for root in roots:
        if not os.path.isdir(root):
            print(f"Not a directory, skipped: {root}", file=sys.stderr)
            continue
        updated, skipped, failed = process(root, args.dry_run)
        print(f"{root}: updated={updated} skipped={len(skipped)} failed={len(failed)}")
        total_updated += updated
        total_skipped.extend(skipped)
        total_failed.extend(failed)

    for path, reason in total_skipped:
        print(f"SKIP {path} -> {reason}")
    for path, reason in total_failed:
        print(f"FAIL {path} -> {reason}")

    if total_failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
