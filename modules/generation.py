"""The lifecycle of a generation request, shared by the txt2img/img2img tabs and the REST API."""

from contextlib import closing

import modules.shared as shared
from modules import processing
from modules.shared import opts
from modules.ui_common import plaintext_to_html


_OUTDIR_OPTIONS = {
    "txt2img": ("outdir_txt2img_samples", "outdir_txt2img_grids"),
    "img2img": ("outdir_img2img_samples", "outdir_img2img_grids"),
}


def get_outdirs(kind):
    """Returns the (samples, grids) output directories for a request kind, with the global directories applied."""
    samples, grids = _OUTDIR_OPTIONS[kind]
    return opts.outdir_samples or getattr(opts, samples), opts.outdir_grids or getattr(opts, grids)


def run_generation(p, use_scripts=True):
    """Runs a request to completion and returns its Processed result.

    The scripts get the first go, since a selectable script may produce the results itself; when there is
    none, or it declines, the pipeline runs instead. `p` is closed and the progress bar is reset before
    returning, so callers only have to serialise the result.
    """
    with closing(p):
        processed = p.scripts.run(p, *p.script_args) if use_scripts else None

        if processed is None:
            processed = processing.process_images(p)

    shared.total_tqdm.clear()

    return processed


def ui_results(processed):
    """The four outputs every generation tab returns: gallery, generation info, infotext and html log."""
    generation_info_js = processed.js()
    if opts.samples_log_stdout:
        print(generation_info_js)

    if opts.do_not_show_images:
        processed.images = []

    return processed.images, generation_info_js, plaintext_to_html(processed.info), plaintext_to_html(processed.comments, classname="comments")
