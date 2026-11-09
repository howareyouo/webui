from modules import ui_extra_networks, sd_hijack
from modules.ui_extra_networks import quote_js


class ExtraNetworksPageTextualInversion(ui_extra_networks.ExtraNetworksPage):
    local_preview_suffix = ".preview"

    def __init__(self):
        super().__init__('Textual Inversion')
        self.allow_negative_prompt = True

    def refresh(self):
        sd_hijack.model_hijack.embedding_db.load_textual_inversion_embeddings(force_reload=True)

    def describe_item(self, name, index):
        embedding = sd_hijack.model_hijack.embedding_db.word_embeddings.get(name)
        if embedding is None:
            return None

        search_terms = [self.search_terms_from_path(embedding.filename)]
        if embedding.hash:
            search_terms.append(embedding.hash)

        return {
            "filename": embedding.filename,
            "shorthash": embedding.shorthash,
            "search_terms": search_terms,
            "prompt": quote_js(embedding.name),
        }

    def list_item_names(self):
        return sd_hijack.model_hijack.embedding_db.word_embeddings

    def allowed_directories_for_previews(self):
        return list(sd_hijack.model_hijack.embedding_db.embedding_dirs)
