import os

from modules import shared, ui_extra_networks
from modules.ui_extra_networks import quote_js
from modules.hashes import sha256_from_cache


class ExtraNetworksPageHypernetworks(ui_extra_networks.ExtraNetworksPage):
    local_preview_suffix = ".preview"

    def __init__(self):
        super().__init__('Hypernetworks')

    def refresh(self):
        shared.reload_hypernetworks()

    def describe_item(self, name, index):
        full_path = shared.hypernetworks.get(name)
        if full_path is None:
            return None

        path = os.path.splitext(full_path)[0]
        sha256 = sha256_from_cache(full_path, f'hypernet/{name}')
        search_terms = [self.search_terms_from_path(path)]
        if sha256:
            search_terms.append(sha256)

        return {
            "filename": full_path,
            "shorthash": sha256[0:10] if sha256 else None,
            "search_terms": search_terms,
            "prompt": quote_js(f"<hypernet:{name}:") + " + opts.extra_networks_default_multiplier + " + quote_js(">"),
        }

    def list_item_names(self):
        return shared.hypernetworks

    def allowed_directories_for_previews(self):
        return [shared.cmd_opts.hypernetwork_dir]
