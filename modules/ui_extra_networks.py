"""Extra networks pages: thin composition of the data catalogue and the card renderer.

- modules/ui_extra_networks_catalogue.py owns the data: item caches, metadata,
  filesystem lookups and the subdir enumeration.
- modules/ui_extra_networks_cards.py owns the HTML: card templates, hidden-model
  filtering and pane assembly.
- This module keeps the public surface pages and extensions build on: ExtraNetworksPage
  delegates to its catalogue/cards, and subclasses implement the catalogue hooks
  (describe_item, list_item_names, allowed_directories_for_previews) plus refresh().
"""

import os.path

from modules import shared, ui_extra_networks_user_metadata, images, infotext_utils

from modules.ui_extra_networks_cards import quote_js  # noqa: F401  (re-exported for pages and extensions)
from modules.ui_extra_networks_catalogue import (  # noqa: F401  (re-exported for the API module and extensions)
    allowed_preview_extensions,
    allowed_preview_extensions_with_extra,
    default_allowed_preview_extensions,
)
from modules.ui_extra_networks_catalogue import Catalogue
from modules.ui_extra_networks_cards import Cards


extra_pages = []
allowed_dirs = set()


def register_page(page):
    """registers extra networks page for the UI; recommend doing it in on_before_ui() callback for extensions"""

    extra_pages.append(page)
    allowed_dirs.clear()
    allowed_dirs.update(set(sum([x.allowed_directories_for_previews() for x in extra_pages], [])))


def find_page(name):
    return next((x for x in extra_pages if x.name == name), None)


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
        self.catalogue = Catalogue(self)
        self.cards = Cards(self)

    @property
    def lister(self):
        return self.catalogue.lister

    @property
    def items(self):
        return self.catalogue.items

    @property
    def metadata(self):
        return self.catalogue.metadata

    def refresh(self):
        pass

    def find_item(self, name, default=None):
        return self.catalogue.find_item(name, default)

    def store_item(self, name, item):
        self.catalogue.store_item(name, item)

    def get_item_metadata(self, name):
        return self.catalogue.get_item_metadata(name)

    def read_user_metadata(self, item, use_cache=True):
        self.catalogue.read_user_metadata(item, use_cache)

    def link_preview(self, filename):
        return self.catalogue.link_preview(filename)

    def get_allowed_directories_abspath(self):
        return self.catalogue.get_allowed_directories_abspath()

    def search_terms_from_path(self, filename, possible_directories=None):
        return self.catalogue.search_terms_from_path(filename, possible_directories)

    def create_item_html(self, tabname, item, template=None):
        return self.cards.item_html(tabname, item, template)

    def create_card_view_html(self, tabname: str, *, none_message) -> str:
        return self.cards.card_view(tabname, self.catalogue.items.values(), none_message=none_message)

    def create_html(self, tabname, *, empty=False):
        """Generates an HTML string for the current pane.

        Args:
            tabname: The name of the active tab.
            empty: create an empty HTML page with no items

        Returns:
            HTML formatted string.
        """
        catalogue = self.catalogue
        catalogue.reset()

        items_list = [] if empty else catalogue.list_items()
        catalogue.items = {x["name"]: x for x in items_list}

        # Populate the instance metadata for each item.
        for item in catalogue.items.values():
            metadata = item.get("metadata")
            if metadata:
                catalogue.metadata[item["name"]] = metadata

            if "user_metadata" not in item:
                catalogue.read_user_metadata(item)

        subdirs = {} if empty else catalogue.subdirs()
        subdirs_html = self.cards.subdirs_html(tabname, subdirs)
        items_html = self.cards.card_view(tabname, catalogue.items.values(), none_message="Loading..." if empty else None)

        return self.cards.pane(tabname, items_html=items_html, subdirs_html=subdirs_html)

    def describe_item(self, name, index):
        """Returns the fields of a single item that the rest of the item dict cannot be derived from,
        or None if the item does not exist.

        Must contain "filename". Any other key (name, shorthash, search_terms, local_preview,
        metadata, onclick, prompt, ...) is optional and overrides the default, other keys are added
        to the item as-is. Pages that need full control override create_item() instead.
        """
        raise NotImplementedError()

    def create_item(self, name, index=None, enable_filter=True):
        return self.catalogue.create_item(name, index, enable_filter)

    def list_item_names(self):
        """Returns the iterable of item names this page lists; subclasses override."""
        raise NotImplementedError()

    def list_items(self):
        return self.catalogue.list_items()

    def allowed_directories_for_previews(self):
        raise NotImplementedError()

    def get_sort_keys(self, path):
        return self.catalogue.get_sort_keys(path)

    def find_preview(self, path):
        return self.catalogue.find_preview(path)

    def find_embedded_preview(self, path, name, metadata):
        return self.catalogue.find_embedded_preview(path, name, metadata)

    def find_description(self, path):
        return self.catalogue.find_description(path)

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


def preview_image_from_gallery(index, gallery):
    """Clamps a gallery index and returns the selected image with its parsed generation info."""

    index = int(index)
    index = 0 if index < 0 else index
    index = len(gallery) - 1 if index >= len(gallery) else index

    image = infotext_utils.image_from_url_text(gallery[index])
    geninfo, _items = images.read_info_from_image(image)
    return image, geninfo
