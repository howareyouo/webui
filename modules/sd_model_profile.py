"""Model family facts detected from a checkpoint state dict.

`detect_profile` reads nothing but the state dict, so it needs no torch, no GPU and no
model file, and it always answers the same for the same keys and shapes. Code that used
to re-derive the family from the loaded model reads `model.profile` instead; the one
exception is `lowvram.is_needed`, which runs before the model is built.
"""

import dataclasses


@dataclasses.dataclass
class ModelProfile:
    """Facts about the model family, detected once per load and stored as `model.profile`."""

    family: str
    """'sd1', 'sd2', 'sdxl', 'ssd' or 'sd3'"""

    latent_channels: int = 4
    """4, or 16 for SD3"""

    clip_key: str = "txt"
    """cond dict key the text encoder's output is passed under (model.cond_stage_key)"""

    conditioning_key: str = "crossattn"
    """what the UNet expects in cond: 'crossattn', 'hybrid' (inpainting/depth/pix2pix) or 'crossattn-adm' (unclip)"""

    vae_approx_asset: str = ""
    """'', 'xl' or '3' -- family part of the VAE-approx and TAESD file names"""

    inpaint: bool = False
    """True if the UNet takes 9 input channels, i.e. the model is an inpainting one"""

    @property
    def is_sd1(self):
        return self.family == "sd1"

    @property
    def is_sd2(self):
        return self.family == "sd2"

    @property
    def is_sdxl(self):
        return self.family in ("sdxl", "ssd")

    @property
    def is_ssd(self):
        return self.family == "ssd"

    @property
    def is_sd3(self):
        return self.family == "sd3"


def detect_profile(sd):
    """Detect the model family from a checkpoint state dict."""

    diffusion_model_input = sd.get('model.diffusion_model.input_blocks.0.0.weight')
    in_channels = diffusion_model_input.shape[1] if diffusion_model_input is not None else 4

    if 'model.diffusion_model.x_embedder.proj.weight' in sd:
        family = 'sd3'
    elif 'conditioner.embedders.0.model.ln_final.weight' in sd or 'conditioner.embedders.1.model.ln_final.weight' in sd:
        if 'model.diffusion_model.middle_block.1.transformer_blocks.0.attn1.to_q.weight' in sd:
            family = 'sdxl'
        else:
            family = 'ssd'
    else:
        cond_proj_weight = sd.get('cond_stage_model.model.transformer.resblocks.0.attn.in_proj_weight')
        family = 'sd2' if cond_proj_weight is not None and cond_proj_weight.shape[1] == 1024 else 'sd1'

    if family in ('sdxl', 'ssd', 'sd3'):
        # sgm and SD3 models concatenate inpaint latents in their own apply_model
        conditioning_key = 'crossattn'
    elif 'embedder.model.ln_final.weight' in sd:
        conditioning_key = 'crossattn-adm'
    elif in_channels in (8, 9) or 'depth_model.model.pretrained.act_postprocess3.0.project.0.bias' in sd:
        conditioning_key = 'hybrid'
    else:
        conditioning_key = 'crossattn'

    return ModelProfile(
        family=family,
        latent_channels=16 if family == 'sd3' else 4,
        conditioning_key=conditioning_key,
        vae_approx_asset={'sdxl': 'xl', 'ssd': 'xl', 'sd3': '3'}.get(family, ''),
        inpaint=in_channels == 9,
    )
