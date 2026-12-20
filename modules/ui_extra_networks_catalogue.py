"""The Extra network data catalogue: which items a page lists and what is known about them.

One catalogue per page. It owns the item cache, the sidecar-metadata cache, the
filesystem helpers (MassFileLister, allowed directories, sort keys, preview
lookup) and the subdir enumeration for the pane's directory buttons. It produces
plain item dicts and never touches HTML; rendering lives in
modules/ui_extra_networks_cards.py.

A page drives its catalogue through three hooks it implements:
- ``describe_item(name, index)`` — the fields of one item, or None to skip it
- ``list_item_names()`` — the names this page lists
- ``allowed_directories_for_previews()`` — the directories items live in
"""

import functools
import json
import os
import os.path
import urllib.parse
from pathlib import Path

from modules import extra_networks, shared, util


default_allowed_preview_extensions = ["png", "jpg", "jpeg", "webp", "gif", "mp4"]


@functools.cache
def allowed_preview_extensions_with_extra(extra_extensions=None):
    return set(default_allowed_preview_extensions) | set(extra_extensions or [])


def allowed_preview_extensions():
    return allowed_preview_extensions_with_extra((shared.opts.samples_format, ))


class Catalogue:
    """Item store and filesystem lookups for one ExtraNetworksPage."""

    def __init__(self, page):
        self.page = page
        self.items = {}
        self.metadata = {}
        self.lister = util.MassFileLister()
        self._user_metadata_cache = {}  # filename -> ((mtime, size), parsed json)
        self._allowed_dirs_cache = None  # (raw dirs tuple, abspath list)

    def reset(self):
        self.lister.reset()
        self.metadata = {}

    # --- item store -----------------------------------------------------------

    def find_item(self, name, default=None):
        """Returns the cached item dict for `name`, or `default` if the page has not built it yet."""
        return self.items.get(name, default)

    def store_item(self, name, item):
        """Stores an item built on demand (e.g. by the get-single-card route) in the page cache."""
        self.items[name] = item

    def get_item_metadata(self, name):
        """Returns the sidecar metadata dict for `name`, or None."""
        return self.metadata.get(name)

    # --- filesystem lookups -----------------------------------------------------

    def read_user_metadata(self, item, use_cache=True):
        filename = item.get("filename", None)

        # 无 .json 侧车文件时走 lister 的缓存 stat, 代价可忽略, 无需再缓存内容
        entry = self.lister.find(os.path.splitext(filename)[0] + '.json') if (use_cache and filename) else None

        metadata = None
        if entry is not None:
            _, mtime, _, size = entry
            cached = self._user_metadata_cache.get(filename)
            if cached is not None and cached[0] == (mtime, size):
                metadata = cached[1]

        if metadata is None:
            metadata = extra_networks.get_user_metadata(filename, lister=self.lister if use_cache else None)
            if entry is not None:
                self._user_metadata_cache[filename] = ((mtime, size), metadata)

        desc = metadata.get("description", None)
        if desc is not None:
            item["description"] = desc

        item["user_metadata"] = metadata

    def link_preview(self, filename):
        quoted_filename = urllib.parse.quote(filename.replace('\\', '/'))
        mtime, c, s = self.lister.mctime(filename)
        return f"./sd_extra_networks/thumb?filename={quoted_filename}&mtime={mtime}"

    def get_allowed_directories_abspath(self):
        """allowed_directories_for_previews 的 os.path.abspath 结果, 按原始目录元组缓存。

        每张卡片的路径前缀匹配都要用, 目录集合本身几乎不变。
        """
        dirs = tuple(self.page.allowed_directories_for_previews())
        cached = self._allowed_dirs_cache
        if cached is None or cached[0] != dirs:
            cached = (dirs, [os.path.abspath(x) for x in dirs])
            self._allowed_dirs_cache = cached
        return cached[1]

    def search_terms_from_path(self, filename, possible_directories=None):
        if possible_directories is None:
            possible_directories = self.get_allowed_directories_abspath()
        for parentdir in possible_directories:
            if filename.startswith(parentdir):
                return os.path.relpath(filename, parentdir).replace('\\', '/')
        return ""

    def get_sort_keys(self, path):
        """
        List of default keys used for sorting in the UI.
        """
        pth = Path(path)
        mtime, ctime, size = self.lister.mctime(path)
        return {
            "created": int(ctime),
            "modified": int(mtime),
            "name": pth.name.lower(),
            "path": str(pth).lower(),
            "size": size
        }

    def find_preview(self, path):
        """
        Find a preview PNG for a given path (without extension) and call link_preview on it.
        """

        potential_files = sum([[f"{path}.{ext}", f"{path}.preview.{ext}"] for ext in allowed_preview_extensions()], [])

        for file in potential_files:
            if self.lister.exists(file):
                return self.link_preview(file)

        return None

    def find_embedded_preview(self, path, name, metadata):
        """
        Find if embedded preview exists in safetensors metadata and return endpoint for it.
        """

        file = f"{path}.safetensors"
        if self.lister.exists(file) and 'ssmd_cover_images' in metadata and len(list(filter(None, json.loads(metadata['ssmd_cover_images'])))) > 0:
            return f"./sd_extra_networks/cover-images?page={self.page.extra_networks_tabname}&item={name}"

        return None

    def find_description(self, path):
        """
        Find and read a description file for a given path (without extension).
        """
        for file in [f"{path}.txt", f"{path}.description.txt"]:
            if not self.lister.exists(file):
                continue

            try:
                with open(file, "r", encoding="utf-8", errors="replace") as f:
                    return f.read()
            except OSError:
                pass
        return None

    # --- enumeration -------------------------------------------------------------

    def create_item(self, name, index=None, enable_filter=True):
        fields = self.page.describe_item(name, index)
        if fields is None:
            return None

        filename = fields["filename"]
        path = os.path.splitext(filename)[0]
        return {
            "name": name,
            "filename": filename,
            "shorthash": None,
            "preview": self.find_preview(path),
            "description": self.find_description(path),
            "search_terms": [self.search_terms_from_path(filename)],
            "local_preview": f"{path}{self.page.local_preview_suffix}.{shared.opts.samples_format}",
            "sort_keys": {"default": index, **self.get_sort_keys(filename)},
            **fields,
        }

    def list_items(self):
        # instantiate a list to protect against concurrent modification
        names = list(self.page.list_item_names())
        for index, name in enumerate(names):
            item = self.create_item(name, index)
            if item is not None:
                yield item

    def subdirs(self):
        """The directories shown as filter buttons in the pane, keyed by their path relative to the page root."""
        subdirs = {}
        for parentdir in [os.path.abspath(x) for x in self.page.allowed_directories_for_previews()]:
            for root, dirs, _ in sorted(os.walk(parentdir, followlinks=True), key=lambda x: shared.natural_sort_key(x[0])):
                for dirname in sorted(dirs, key=shared.natural_sort_key):
                    x = os.path.join(root, dirname)

                    if not os.path.isdir(x):
                        continue

                    subdir = os.path.abspath(x)[len(parentdir):].replace("\\", "/")

                    if shared.opts.extra_networks_dir_button_function:
                        if not subdir.startswith("/"):
                            subdir = "/" + subdir
                    else:
                        while subdir.startswith("/"):
                            subdir = subdir[1:]

                    with os.scandir(x) as it:
                        is_empty = next(it, None) is None
                    if not is_empty and not subdir.endswith("/"):
                        subdir = subdir + "/"

                    if ("/." in subdir or subdir.startswith(".")) and not shared.opts.extra_networks_show_hidden_directories:
                        continue

                    subdirs[subdir] = 1

        if subdirs:
            subdirs = {"": 1, **subdirs}

        return subdirs
