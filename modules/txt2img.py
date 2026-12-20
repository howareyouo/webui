import json

import gradio as gr
from PIL import Image

import modules.scripts
from modules import generation, infotext_utils
from modules.infotext_utils import parse_generation_parameters
import modules.shared as shared
from modules.ui_common import plaintext_to_html


def txt2img_create_processing(id_task: str, request: gr.Request, *args, force_enable_hr=False):
    """Compatibility seam: builds the processing object from the positional Gradio args."""
    values = args[:len(generation.txt2img_request_fields)]
    script_args = args[len(generation.txt2img_request_fields):]
    req = generation.txt2img_request(values, script_args, user=request.username)
    return generation.build_txt2img_processing(req, force_enable_hr=force_enable_hr, scripts=modules.scripts.scripts_txt2img)


def txt2img_upscale(id_task: str, request: gr.Request, gallery, gallery_index, generation_info, *args):
    assert len(gallery) > 0, 'No image to upscale'
    assert 0 <= gallery_index < len(gallery), f'Bad image index: {gallery_index}'

    p = txt2img_create_processing(id_task, request, *args, force_enable_hr=True)
    p.batch_size = 1
    p.n_iter = 1
    # txt2img_upscale attribute that signifies this is called by txt2img_upscale
    p.txt2img_upscale = True

    geninfo = json.loads(generation_info)

    image_info = gallery[gallery_index] if 0 <= gallery_index < len(gallery) else gallery[0]
    p.firstpass_image = infotext_utils.image_from_url_text(image_info)

    parameters = parse_generation_parameters(geninfo.get('infotexts')[gallery_index], [])
    p.seed = parameters.get('Seed', -1)
    p.subseed = parameters.get('Variation seed', -1)

    p.override_settings['save_images_before_highres_fix'] = False

    processed = generation.run_generation(p)

    new_gallery = []
    for i, image in enumerate(gallery):
        if i == gallery_index:
            geninfo["infotexts"][gallery_index: gallery_index+1] = processed.infotexts
            new_gallery.extend(processed.images)
        else:
            fake_image = Image.new(mode="RGB", size=(1, 1))
            fake_image.already_saved_as = image["name"].rsplit('?', 1)[0]
            new_gallery.append(fake_image)

    geninfo["infotexts"][gallery_index] = processed.info

    return new_gallery, json.dumps(geninfo), plaintext_to_html(processed.info), plaintext_to_html(processed.comments, classname="comments")


def txt2img(id_task: str, request: gr.Request, *args):
    p = txt2img_create_processing(id_task, request, *args)

    processed = generation.run_generation(p)

    return generation.ui_results(processed)
