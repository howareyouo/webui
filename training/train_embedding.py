"""Train a textual inversion embedding from the command line, reusing the webui training code.

Run it with the repo venv:

    venv/Scripts/python.exe training/train_embedding.py --name krystal_jung --data training/datasets/krystal_jung --steps 6000

The script boots the same modules the web UI boots (``initialize.imports`` -> ``initialize.initialize``),
loads the vanilla SD1.5 checkpoint by default (override with ``--ckpt``, or pass ``--ckpt ""`` to fall
back to the ``config.json`` selection), then calls
``modules.textual_inversion.textual_inversion.train_embedding`` directly.
"""

import argparse
import os
import sys
import time
import warnings

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_CKPT = os.path.join(REPO_ROOT, "models", "Stable-diffusion", "v1-5-pruned-emaonly.safetensors")





def parse_args(argv):
    parser = argparse.ArgumentParser(description="Train a textual inversion embedding without the web UI.")
    parser.add_argument("--name", default="krystal_jung", help="embedding name (models/embeddings/<name>.pt)")
    parser.add_argument("--data", default="training/datasets/krystal_jung", help="dataset directory")
    parser.add_argument("--steps", type=int, default=4000, help="target optimizer steps (default 4000 ~= 14 epochs over ~293 images; more vectors / harder faces may need more)")
    parser.add_argument("--lr", default="0.002", help="learn rate (0.005 overshoots on realistic checkpoints)")
    parser.add_argument("--lr-warmup-ratio", type=float, default=0.05,
                        help="fraction of --steps used for a linear LR warmup up to --lr (default 0.05 = 5%%; 0 disables)")
    parser.add_argument("--flip-p", type=float, default=0.5,
                        help="probability of horizontal-flip augmentation on the cached latent (default 0.5; 0 disables)")
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-step", type=int, default=1)
    parser.add_argument("--width", type=int, default=512)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--vectors", type=int, default=5, help="vectors per token; 4-8 gives more capacity for a specific face (default: 5)")
    parser.add_argument("--init-text", default="*", help="init text; empty string starts from zeros")
    parser.add_argument("--template", default="subject.txt")
    parser.add_argument("--log-dir", default="training/logs")
    parser.add_argument("--save-every", type=int, default=500)
    parser.add_argument("--image-every", type=int, default=500, help="preview image interval; 0 disables")
    parser.add_argument("--latent-sampling", default="once", choices=["once", "deterministic", "random"])
    parser.add_argument("--clip-grad-mode", default="disabled", choices=["disabled", "value", "norm"])
    parser.add_argument("--clip-grad-value", default="0.1")
    parser.add_argument("--shuffle-tags", action="store_true")
    parser.add_argument("--tag-drop-out", type=float, default=0.0)
    parser.add_argument("--clip-skip", type=int, default=1, help="CLIP stop at last layers used for training/sampling (overrides config.json)")
    parser.add_argument("--xattention", action=argparse.BooleanOptionalAction, default=True,
                        help="enable xformers/SDP/channels_last cross-attention optimizations during training (default: on)")
    parser.add_argument("--allow-running-ui", action="store_true",
                        help="train even if the WebUI is running (slower because it shares the GPU)")
    parser.add_argument("--ui-wait", type=int, default=120,
                        help="seconds to wait for the WebUI to close before giving up (default: 120)")
    parser.add_argument("--ckpt", default=DEFAULT_CKPT, help="checkpoint path (default: models/Stable-diffusion/v1-5-pruned-emaonly.safetensors; pass an empty string to use the config.json selection)")
    parser.add_argument("--no-overwrite", action="store_true", help="refuse to replace an existing embedding file")
    parser.add_argument("--sample", default=None, help="sample prompt; when set the script only generates images")
    parser.add_argument("--sample-count", type=int, default=2)
    parser.add_argument("--sample-steps", type=int, default=28)
    parser.add_argument("--sample-cfg", type=float, default=7.0)
    parser.add_argument("--sample-seed", type=int, default=1234)
    parser.add_argument("--sample-sampler", default="Euler a")
    parser.add_argument("--sample-out", default="tmp/ti_samples")
    args = parser.parse_args(argv)
    return args


def boot_webui(args):
    os.chdir(REPO_ROOT)
    sys.path.insert(0, REPO_ROOT)
    warnings.filterwarnings("ignore", message=r".*`torch\.utils\._pytree\._register_pytree_node` is deprecated.*", category=FutureWarning)
    warnings.filterwarnings("ignore", message=r".*`resume_download` is deprecated.*", category=FutureWarning)

    sys.argv = [
        sys.argv[0],
        "--skip-load-model-at-start",
        "--textual-inversion-templates-dir",
        os.path.join(REPO_ROOT, "training", "textual_inversion_templates"),
    ]
    if args.xattention:
        sys.argv += ["--xformers", "--opt-sdp-attention", "--opt-channelslast"]
    if args.ckpt:
        sys.argv += ["--ckpt", args.ckpt]

    from modules import initialize

    initialize.imports()
    initialize.check_versions()
    initialize.initialize()

    from modules import shared

    if args.xattention:
        shared.opts.training_xattention_optimizations = True
    shared.opts.CLIP_stop_at_last_layers = args.clip_skip
    print(f"clip_skip: {shared.opts.CLIP_stop_at_last_layers}", flush=True)
    print(
        f"training accelerations: xattention={args.xattention}",
        flush=True,
    )


def load_model():
    from modules import shared

    started = time.time()
    model = shared.sd_model
    if model is None:
        raise SystemExit("failed to load the stable diffusion checkpoint")
    info = model.sd_checkpoint_info
    print(f"checkpoint: {info.name} [{info.shorthash}] loaded in {time.time() - started:.1f}s", flush=True)
    return model


def train(args):
    from modules import devices, sd_hijack, shared
    from modules.textual_inversion import textual_inversion as ti

    lr_warmup_steps = round(args.steps * args.lr_warmup_ratio)
    embedding_file = os.path.join(shared.cmd_opts.embeddings_dir, f"{args.name}.pt")
    if os.path.exists(embedding_file) and args.no_overwrite:
        raise SystemExit(f"embedding already exists: {embedding_file}")

    apply_optimizations = shared.opts.training_xattention_optimizations
    started = time.time()
    try:
        if not apply_optimizations:
            sd_hijack.undo_optimizations()

        ti.create_embedding(args.name, args.vectors, True, init_text=args.init_text)
        sd_hijack.model_hijack.embedding_db.load_textual_inversion_embeddings(force_reload=True)
        print(f"embedding created from scratch: {embedding_file}", flush=True)
        print(
            f"attention optimizer: {getattr(sd_hijack.current_optimizer, 'name', None)}",
            flush=True,
        )
        print(
            "training: "
            f"data={args.data} steps={args.steps} lr={args.lr} batch={args.batch_size} "
            f"gradient_step={args.gradient_step} res={args.width}x{args.height} template={args.template} "
            f"flip_p={args.flip_p} lr_warmup={lr_warmup_steps}",
            flush=True,
        )

        embedding, filename = ti.train_embedding(
            None,  # id_task, only used by the UI call queue
            args.name,
            args.lr,
            args.batch_size,
            args.gradient_step,
            os.path.join(REPO_ROOT, args.data) if not os.path.isabs(args.data) else args.data,
            args.log_dir,
            args.width,
            args.height,
            False,  # varsize
            args.steps,
            args.clip_grad_mode,
            args.clip_grad_value,
            args.shuffle_tags,
            args.tag_drop_out,
            args.latent_sampling,
            False,  # use_weight
            args.image_every,
            args.save_every,
            args.template,
            True,  # save_image_with_stored_embedding
            False,  # preview_from_txt2img
            "",  # preview_prompt
            "",  # preview_negative_prompt
            20,  # preview_steps
            "Euler a",  # preview_sampler_name
            7,  # preview_cfg_scale
            -1,  # preview_seed
            args.width,  # preview_width
            args.height,  # preview_height
            flip_p=args.flip_p,
            lr_warmup_steps=lr_warmup_steps,
        )
    finally:
        if not apply_optimizations:
            sd_hijack.apply_optimizations()
        devices.torch_gc()

    elapsed = time.time() - started
    print(f"finished: step={embedding.step} file={filename} elapsed={elapsed / 60:.1f} min", flush=True)
    if shared.state.interrupted:
        print("state: interrupted", flush=True)
    return embedding, filename


def sample(args):
    from contextlib import closing

    from modules import processing, shared

    os.makedirs(args.sample_out, exist_ok=True)
    p = processing.StableDiffusionProcessingTxt2Img(
        sd_model=shared.sd_model,
        prompt=args.sample,
        negative_prompt="lowres, bad anatomy, worst quality, blurry",
        steps=args.sample_steps,
        sampler_name=args.sample_sampler,
        cfg_scale=args.sample_cfg,
        seed=args.sample_seed,
        width=512,
        height=512,
        batch_size=args.sample_count,
        do_not_save_grid=True,
        do_not_save_samples=True,
    )
    with closing(p):
        processed = processing.process_images(p)

    for index, image in enumerate(processed.images, start=1):
        path = os.path.join(args.sample_out, f"sample-{index:02d}.png")
        image.save(path)
        print(path, flush=True)


def running_webui_ports(ports=(7860, 7861)):
    import socket

    found = []
    for port in ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.5)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                found.append(port)
    return found


def ensure_webui_closed(args):
    ports = running_webui_ports()
    if not ports:
        return True
    listed = ", ".join(f"127.0.0.1:{port}" for port in ports)
    print(
        f"WARNING: WebUI is running at {listed}.\n"
        "         It keeps a model in GPU memory and will slow down training.\n"
        "         Close the WebUI (or unload its model) to train at full speed.",
        flush=True,
    )
    if args.allow_running_ui:
        print("WARNING: --allow-running-ui set; continuing with the WebUI running (slower).", flush=True)
        return True
    if args.ui_wait <= 0:
        print("ERROR: close the WebUI and re-run, or pass --allow-running-ui to train anyway.", flush=True)
        return False
    print(f"Waiting up to {args.ui_wait}s for the WebUI to close...", flush=True)
    deadline = time.time() + args.ui_wait
    while time.time() < deadline:
        time.sleep(2)
        if not running_webui_ports():
            print("WebUI closed; continuing training.", flush=True)
            return True
    print(
        "ERROR: WebUI is still running; training not started (it would be much slower).\n"
        "       Close the WebUI and re-run, or pass --allow-running-ui to train anyway.",
        flush=True,
    )
    return False


def main(argv):
    args = parse_args(argv)
    if not args.sample and not ensure_webui_closed(args):
        return 2
    boot_webui(args)
    load_model()
    if args.sample:
        sample(args)
        return 0
    _embedding, filename = train(args)

    import torch

    data = torch.load(filename, map_location="cpu", weights_only=False)
    vec = next(iter(data["string_to_param"].values())) if "string_to_param" in data else None
    print(
        f"result: file={filename} step={data.get('step')} checkpoint={data.get('sd_checkpoint_name')} "
        f"vectors={None if vec is None else tuple(vec.shape)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
