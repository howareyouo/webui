"""The Extra network card renderer: turns item dicts into HTML.

One renderer per page. It owns the card template expansion (preview, onclick,
sort keys, search terms, hidden-model filtering) and the pane assembly. It
consumes item dicts and subdir maps produced by the page's catalogue
(modules/ui_extra_networks_catalogue.py) and never lists the filesystem itself.
"""

import html

from modules import shared, sysinfo


def quote_js(s):
    s = s.replace('\\', '\\\\')
    s = s.replace('"', '\\"')
    return f"'{s}'"


def _strip_preview_suffix(page, filename):
    """preview 图片不带页面配置的 local_preview_suffix (如 .preview), 展示与保存前统一去掉。"""
    suffix = getattr(page, "local_preview_suffix", "")
    if suffix and suffix in filename:
        return filename.replace(suffix, "", 1)
    return filename


class Cards:
    """HTML rendering for one ExtraNetworksPage."""

    def __init__(self, page):
        self.page = page
        self.pane_tpl = shared.html("extra-networks-pane.html")
        self.card_tpl = shared.html("extra-networks-card.html")
        self.btn_metadata_tpl = shared.html("extra-networks-metadata-button.html")
        self.btn_edit_item_tpl = shared.html("extra-networks-edit-item-button.html")

    def item_html(
        self,
        tabname: str,
        item: dict,
        template=None,
    ):
        """Generates HTML for a single ExtraNetworks item.

        Args:
            tabname: The name of the active tab.
            item: Dictionary containing item information.
            template: Optional template string to use.

        Returns:
            If a template is passed: HTML string generated for this item.
                Can be empty if the item is not meant to be shown.
            If no template is passed: A dictionary containing the generated item's attributes.
        """
        page = self.page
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
                "allow_neg": str(page.allow_negative_prompt).lower(),
            })
            onclick = html.escape(onclick)

        btn_metadata = ""
        metadata = item.get("metadata")
        if metadata:
            btn_metadata = self.btn_metadata_tpl.format(
                **{
                    "extra_networks_tabname": page.extra_networks_tabname,
                }
            )
        btn_edit_item = self.btn_edit_item_tpl.format(
            **{
                "tabname": tabname,
                "extra_networks_tabname": page.extra_networks_tabname,
            }
        )

        local_path = ""
        filename = item.get("filename", "")
        for absdir in page.catalogue.get_allowed_directories_abspath():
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
            "size": sysinfo.pretty_bytes(page.catalogue.lister.mctime(filename)[2]),
            "prompt": item.get("prompt", None),
            "save_card_preview": html.escape(f"return saveCardPreview(event, '{tabname}', '{_strip_preview_suffix(page, item['local_preview'])}');"),
            "search_only": " search_only" if search_only else "",
            "search_terms": search_terms_html,
            "sort_keys": sort_keys,
            "tabname": tabname,
            "extra_networks_tabname": page.extra_networks_tabname,
        }

        if template:
            return template.format(**args)
        else:
            return args

    def subdirs_html(self, tabname, subdirs):
        """The filter buttons for the pane's directory row."""
        return "".join([f"""
            <button class='lg secondary gradio-button custom-button' onclick='applyExtraNetworkFilter("{tabname}_{self.page.extra_networks_tabname}", 0, "{subdir}")'>
            {html.escape(subdir if subdir!="" else "all")}
            </button>
            """ for subdir in subdirs])

    def card_view(self, tabname, items, *, none_message=None):
        """Generates HTML for the network Card View section for a tab.

        This HTML goes into the `extra-networks-pane.html` <div> with
        `id='{tabname}_{extra_networks_tabname}_cards`.

        Args:
            tabname: The name of the active tab.
            items: The item dicts to render, in order.
            none_message: HTML text to show when there are no cards.

        Returns:
            HTML formatted string.
        """
        catalogue = self.page.catalogue
        res = []
        for item in items:
            res.append(self.item_html(tabname, item, self.card_tpl))

        if not res:
            dirs = "".join([f"<li>{x}</li>" for x in catalogue.page.allowed_directories_for_previews()])
            res = [none_message or shared.html("extra-networks-no-cards.html").format(dirs=dirs)]

        return "".join(res)

    def pane(self, tabname, *, items_html, subdirs_html):
        """Expands `extra-networks-pane.html` for one page of one tab."""
        return self.pane_tpl.format(
            **{
                "tabname": tabname,
                "extra_networks_tabname": self.page.extra_networks_tabname,
                "subdirs_html": subdirs_html,
                "items_html": items_html,
            }
        )
