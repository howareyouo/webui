import functools
import os.path
import urllib.parse
from base64 import b64decode
from io import BytesIO
from pathlib import Path
from typing import Optional, Union
from dataclasses import dataclass

from modules import shared, ui_extra_networks_user_metadata, errors, extra_networks, util, sysinfo
import json
import html
from fastapi.exceptions import HTTPException
from PIL import Image


extra_pages = []
allowed_dirs = set()
default_allowed_preview_extensions = ["png", "jpg", "jpeg", "webp", "gif", "mp4"]

@functools.cache
def allowed_preview_extensions_with_extra(extra_extensions=None):
    return set(default_allowed_preview_extensions) | set(extra_extensions or [])


def allowed_preview_extensions():
    return allowed_preview_extensions_with_extra((shared.opts.samples_format, ))


@dataclass
class ExtraNetworksItem:
    """Wrapper for dictionaries representing ExtraNetworks items."""
    item: dict

def register_page(page):
    """registers extra networks page for the UI; recommend doing it in on_before_ui() callback for extensions"""

    extra_pages.append(page)
    allowed_dirs.clear()
    allowed_dirs.update(set(sum([x.allowed_directories_for_previews() for x in extra_pages], [])))


def find_page(name):
    return next((x for x in extra_pages if x.name == name), None)


def fetch_file(filename: str = ""):
    from starlette.responses import FileResponse

    if not os.path.isfile(filename):
        raise HTTPException(status_code=404, detail="File not found")

    if not any(Path(x).absolute() in Path(filename).absolute().parents for x in allowed_dirs):
        raise ValueError(f"File cannot be fetched: {filename}. Must be in one of directories registered by extra pages.")

    ext = os.path.splitext(filename)[1].lower()[1:]
    if ext not in allowed_preview_extensions():
        raise ValueError(f"File cannot be fetched: {filename}. Extensions allowed: {allowed_preview_extensions()}.")

    # would profit from returning 304
    return FileResponse(filename, headers={"Accept-Ranges": "bytes"})


def fetch_cover_images(page: str = "", item: str = "", index: int = 0):
    from starlette.responses import Response

    page = find_page(page)
    if page is None:
        raise HTTPException(status_code=404, detail="File not found")

    metadata = page.get_item_metadata(item)
    if metadata is None:
        raise HTTPException(status_code=404, detail="File not found")

    cover_images = json.loads(metadata.get('ssmd_cover_images', {}))
    image = cover_images[index] if index < len(cover_images) else None
    if not image:
        raise HTTPException(status_code=404, detail="File not found")

    try:
        image = Image.open(BytesIO(b64decode(image)))
        buffer = BytesIO()
        image.save(buffer, format=image.format)
        return Response(content=buffer.getvalue(), media_type=image.get_format_mimetype())
    except Exception as err:
        raise ValueError(f"File cannot be fetched: {item}. Failed to load cover image.") from err


def get_metadata(page: str = "", item: str = ""):
    from starlette.responses import JSONResponse

    page = find_page(page)
    if page is None:
        return JSONResponse({})

    metadata = page.get_item_metadata(item)
    if metadata is None:
        return JSONResponse({})

    metadata = {i:metadata[i] for i in metadata if i != 'ssmd_cover_images'}  # those are cover images, and they are too big to display in UI as text

    return JSONResponse({"metadata": json.dumps(metadata, indent=4, ensure_ascii=False)})


def get_single_card(page: str = "", tabname: str = "", name: str = ""):
    from starlette.responses import JSONResponse

    page = find_page(page)

    try:
        item = page.create_item(name, enable_filter=False)
        page.store_item(name, item)
    except Exception as e:
        errors.display(e, "creating item for extra network")
        item = page.find_item(name)

    page.read_user_metadata(item, use_cache=False)
    item_html = page.create_item_html(tabname, item, shared.html("extra-networks-card.html"))

    return JSONResponse({"html": item_html})


def add_pages_to_demo(app):
    app.add_api_route("/sd_extra_networks/thumb", fetch_file, methods=["GET"])
    app.add_api_route("/sd_extra_networks/cover-images", fetch_cover_images, methods=["GET"])
    app.add_api_route("/sd_extra_networks/metadata", get_metadata, methods=["GET"])
    app.add_api_route("/sd_extra_networks/get-single-card", get_single_card, methods=["GET"])


def quote_js(s):
    s = s.replace('\\', '\\\\')
    s = s.replace('"', '\\"')
    return f"'{s}'"


class ExtraNetworksPage:
    # suffix between the item path and the image extension of the preview file written by "Save preview"
    local_preview_suffix = ""

    def __init__(self, title):
        self.title = title
        self.name = title.lower()
        # This is the actual name of the extra networks tab (not txt2img/img2img).
        self.extra_networks_tabname = self.name.replace(" ", "_")
        self.allow_prompt = True
        self.allow_negative_prompt = False
        self.metadata = {}
        self.items = {}
        self.lister = util.MassFileLister()
        self._user_metadata_cache = {}  # filename -> ((mtime, size), parsed json)
        self._allowed_dirs_cache = None  # (raw dirs tuple, abspath list)
        # HTML Templates
        self.pane_tpl = shared.html("extra-networks-pane.html")
        self.card_tpl = shared.html("extra-networks-card.html")
        self.btn_metadata_tpl = shared.html("extra-networks-metadata-button.html")
        self.btn_edit_item_tpl = shared.html("extra-networks-edit-item-button.html")

    def refresh(self):
        pass

    def find_item(self, name, default=None):
        """Returns the cached item dict for `name`, or `default` if the page has not built it yet."""
        return self.items.get(name, default)

    def store_item(self, name, item):
        """Stores an item built on demand (e.g. by the get-single-card route) in the page cache."""
        self.items[name] = item

    def get_item_metadata(self, name):
        """Returns the sidecar metadata dict for `name`, or None."""
        return self.metadata.get(name)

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

        create_item_html 每张卡片都要做一次前缀匹配, 目录集合本身几乎不变。
        """
        dirs = tuple(self.allowed_directories_for_previews())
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

    def create_item_html(
        self,
        tabname: str,
        item: dict,
        template: Optional[str] = None,
    ) -> Union[str, dict]:
        """Generates HTML for a single ExtraNetworks Item.

        Args:
            tabname: The name of the active tab.
            item: Dictionary containing item information.
            template: Optional template string to use.

        Returns:
            If a template is passed: HTML string generated for this item.
                Can be empty if the item is not meant to be shown.
            If no template is passed: A dictionary containing the generated item's attributes.
        """
        preview = item.get("preview", None)
        background_image = ''
        if preview:
            if preview.split('&')[0].endswith('.mp4'):
                background_image = f'<video src="{html.escape(preview)}" class="preview" autoplay loop muted></video>'
            else:
                background_image = f'<img src="{html.escape(preview)}" class="preview" loading="lazy">'

        onclick = item.get("onclick", None)
        if onclick is None:
            # Don't quote prompt/neg_prompt since they are stored as js strings already.
            onclick_js_tpl = "cardClicked('{tabname}', {prompt}, {neg_prompt}, {allow_neg})"
            onclick = onclick_js_tpl.format(**{
                "tabname": tabname,
                "prompt": item["prompt"],
                "neg_prompt": item.get("negative_prompt", "''"),
                "allow_neg": str(self.allow_negative_prompt).lower(),
            })
            onclick = html.escape(onclick)

        btn_metadata = ""
        metadata = item.get("metadata")
        if metadata:
            btn_metadata = self.btn_metadata_tpl.format(
                **{
                    "extra_networks_tabname": self.extra_networks_tabname,
                }
            )
        btn_edit_item = self.btn_edit_item_tpl.format(
            **{
                "tabname": tabname,
                "extra_networks_tabname": self.extra_networks_tabname,
            }
        )

        local_path = ""
        filename = item.get("filename", "")
        for absdir in self.get_allowed_directories_abspath():
            if filename.startswith(absdir):
                local_path = filename[len(absdir):]

        # if this is true, the item must not be shown in the default view, and must instead only be
        # shown when searching for it
        if shared.opts.extra_networks_hidden_models == "Always":
            search_only = False
        else:
            search_only = "/." in local_path or "\\." in local_path

        if search_only and shared.opts.extra_networks_hidden_models == "Never":
            return ""

        sort_keys = " ".join([
            f'data-sort-{k}="{html.escape(str(v))}"'
            for k, v in item.get("sort_keys", {}).items()
        ]).strip()

        search_terms_html = ""
        for search_term in item.get("search_terms", []):
            search_terms_html += f"<div class='hidden search_terms{' search_only' if search_only else ''}'>{search_term}</div>"

        description = (item.get("description", "") or "" if shared.opts.extra_networks_card_show_desc else "")
        if not shared.opts.extra_networks_card_description_is_html:
            description = html.escape(description)

        # Some items here might not be used depending on HTML template used.
        args = {
            "background_image": background_image,
            "card_clicked": onclick,
            "description": description,
            "edit_button": btn_edit_item,
            "local_preview": quote_js(item["local_preview"]),
            "metadata_button": btn_metadata,
            "name": html.escape(item["name"]),
            "filename": filename,
            "size": sysinfo.pretty_bytes(self.lister.mctime(filename)[2]),
            "prompt": item.get("prompt", None),
            "save_card_preview": html.escape(f"return saveCardPreview(event, '{tabname}', '{item['local_preview']}');"),
            "search_only": " search_only" if search_only else "",
            "search_terms": search_terms_html,
            "sort_keys": sort_keys,
            "tabname": tabname,
            "extra_networks_tabname": self.extra_networks_tabname,
        }

        if template:
            return template.format(**args)
        else:
            return args

    def create_card_view_html(self, tabname: str, *, none_message) -> str:
        """Generates HTML for the network Card View section for a tab.

        This HTML goes into the `extra-networks-pane.html` <div> with
        `id='{tabname}_{extra_networks_tabname}_cards`.

        Args:
            tabname: The name of the active tab.
            none_message: HTML text to show when there are no cards.

        Returns:
            HTML formatted string.
        """
        res = []
        for item in self.items.values():
            res.append(self.create_item_html(tabname, item, self.card_tpl))

        if not res:
            dirs = "".join([f"<li>{x}</li>" for x in self.allowed_directories_for_previews()])
            res = [none_message or shared.html("extra-networks-no-cards.html").format(dirs=dirs)]

        return "".join(res)

    def create_html(self, tabname, *, empty=False):
        """Generates an HTML string for the current pane.

        The generated HTML uses `extra-networks-pane.html` as a template.

        Args:
            tabname: The name of the active tab.
            empty: create an empty HTML page with no items

        Returns:
            HTML formatted string.
        """
        self.lister.reset()
        self.metadata = {}

        items_list = [] if empty else self.list_items()
        self.items = {x["name"]: x for x in items_list}

        # Populate the instance metadata for each item.
        for item in self.items.values():
            metadata = item.get("metadata")
            if metadata:
                self.metadata[item["name"]] = metadata

            if "user_metadata" not in item:
                self.read_user_metadata(item)

        subdirs = {}
        # empty=True 只是占位页, interface.load 时的完整重建会重新生成目录按钮, 无需遍历
        for parentdir in ([os.path.abspath(x) for x in self.allowed_directories_for_previews()] if not empty else []):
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

        subdirs_html = "".join([f"""
            <button class='lg secondary gradio-button custom-button' onclick='applyExtraNetworkFilter("{tabname}_{self.extra_networks_tabname}", 0, "{subdir}")'>
            {html.escape(subdir if subdir!="" else "all")}
            </button>
            """ for subdir in subdirs])

        return self.pane_tpl.format(
            **{
                "tabname": tabname,
                "extra_networks_tabname": self.extra_networks_tabname,
                "subdirs_html": subdirs_html,
                "items_html": self.create_card_view_html(tabname, none_message="Loading..." if empty else None),
            }
        )

    def describe_item(self, name, index):
        """Returns the fields of a single item that the rest of the item dict cannot be derived from,
        or None if the item does not exist.

        Must contain "filename". Any other key (name, shorthash, search_terms, local_preview,
        metadata, onclick, prompt, ...) is optional and overrides the default, other keys are added
        to the item as-is. Pages that need full control override create_item() instead.
        """
        raise NotImplementedError()

    def create_item(self, name, index=None, enable_filter=True):
        fields = self.describe_item(name, index)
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
            "local_preview": f"{path}{self.local_preview_suffix}.{shared.opts.samples_format}",
            "sort_keys": {"default": index, **self.get_sort_keys(filename)},
            **fields,
        }

    def list_item_names(self):
        """Returns the iterable of item names this page lists; subclasses override."""
        raise NotImplementedError()

    def list_items(self):
        # instantiate a list to protect against concurrent modification
        names = list(self.list_item_names())
        for index, name in enumerate(names):
            item = self.create_item(name, index)
            if item is not None:
                yield item

    def allowed_directories_for_previews(self):
        raise NotImplementedError()

    def get_sort_keys(self, path):
        """
        List of default keys used for sorting in the UI.
        """
        pth = Path(path)
        # stat = pth.stat()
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
            return f"./sd_extra_networks/cover-images?page={self.extra_networks_tabname}&item={name}"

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

    def create_user_metadata_editor(self, ui, tabname):
        return ui_extra_networks_user_metadata.UserMetadataEditor(ui, tabname, self)


def initialize():
    extra_pages.clear()


def register_default_pages():
    from modules.ui_extra_networks_textual_inversion import ExtraNetworksPageTextualInversion
    from modules.ui_extra_networks_hypernets import ExtraNetworksPageHypernetworks
    from modules.ui_extra_networks_checkpoints import ExtraNetworksPageCheckpoints
    register_page(ExtraNetworksPageCheckpoints())
    register_page(ExtraNetworksPageTextualInversion())
    register_page(ExtraNetworksPageHypernetworks())




def pages_in_preferred_order(pages):
    tab_order = [x.lower().strip() for x in shared.opts.ui_extra_networks_tab_reorder.split(",")]

    def tab_name_score(name):
        name = name.lower()
        for i, possible_match in enumerate(tab_order):
            if possible_match in name:
                return i

        return len(pages)

    tab_scores = {page.name: (tab_name_score(page.name), original_index) for original_index, page in enumerate(pages)}

    return sorted(pages, key=lambda x: tab_scores[x.name])




def path_is_parent(parent_path, child_path):
    parent_path = os.path.abspath(parent_path)
    child_path = os.path.abspath(child_path)

    return child_path.startswith(parent_path)
