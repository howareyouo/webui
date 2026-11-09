from modules import ui_extra_networks_user_metadata, sd_vae, shared


class CheckpointUserMetadataEditor(ui_extra_networks_user_metadata.UserMetadataEditor):
    extra_fields = (
        {
            "key": "vae",
            "label": "Preferred VAE",
            "elem_id": "checpoint_edit_user_metadata_preferred_vae",
            "choices": lambda: ["Automatic", "None"] + list(sd_vae.vae_dict),
            "value": "None",
            "refresh": sd_vae.refresh_vae_list,
        },
    )

    def save_user_metadata(self, name, desc, notes, *extra_values):
        super().save_user_metadata(name, desc, notes, *extra_values)

        if name == shared.sd_model.sd_checkpoint_info.name_for_extra:
            sd_vae.reload_vae_weights()
