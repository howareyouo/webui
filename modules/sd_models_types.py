from ldm.models.diffusion.ddpm import LatentDiffusion
from typing import TYPE_CHECKING

from modules.sd_model_profile import ModelProfile


if TYPE_CHECKING:
    from modules.sd_models import CheckpointInfo


class WebuiSdModel(LatentDiffusion):
    """This class is not actually instantinated, but its fields are created and fieeld by webui"""

    lowvram: bool
    """True if lowvram/medvram optimizations are enabled -- see modules.lowvram for more info"""

    sd_model_hash: str
    """short hash, 10 first characters of SHA1 hash of the model file; may be None if --no-hashing flag is used"""

    sd_model_checkpoint: str
    """path to the file on disk that model weights were obtained from"""

    sd_checkpoint_info: 'CheckpointInfo'
    """structure with additional information about the file with model's weights"""

    profile: ModelProfile
    """model family detected from the checkpoint; see modules.sd_model_profile"""

    is_sdxl: bool
    """True if the model's architecture is SDXL or SSD -- copied from profile for extensions"""

    is_ssd: bool
    """True if the model is SSD -- copied from profile for extensions"""

    is_sd2: bool
    """True if the model's architecture is SD 2.x -- copied from profile for extensions"""

    is_sd1: bool
    """True if the model's architecture is SD 1.x -- copied from profile for extensions"""

    is_sd3: bool
    """True if the model is SD 3 -- copied from profile for extensions"""

    is_sdxl_inpaint: bool
    """True if the model is an SDXL inpainting model -- copied from profile for extensions"""

    latent_channels: int
    """number of layer in latent image representation; will be 16 in SD3 and 4 in other version"""
