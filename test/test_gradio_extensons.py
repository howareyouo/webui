"""Gradio 5 preprocess guards installed by modules/gradio_extensons.py."""

import gradio as gr

from modules import gradio_extensons  # noqa: F401  installs the patches


def test_slider_preprocess_none_falls_back_to_minimum():
    slider = gr.Slider(minimum=1, maximum=50, step=1, value=20)
    assert slider.preprocess(None) == 1
    assert slider.preprocess(25) == 25
