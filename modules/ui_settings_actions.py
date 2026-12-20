"""Actions-tab callbacks for the Settings tab: model unload/reload, script reload, sysinfo and checkpoint hashing."""

from concurrent.futures import ThreadPoolExecutor, as_completed

from modules import sd_models, scripts, sysinfo, timer, ui_gradio_extensions


def call_func_and_return_text(func, text):
    def handler():
        t = timer.Timer()
        func()
        t.record(text)

        return f'{text} in {t.total:.1f}s'

    return handler


def reload_scripts():
    scripts.reload_script_body_only()
    ui_gradio_extensions.reload_javascript()  # need to refresh the html page


def check_file(x):
    if x is None:
        return ''

    if sysinfo.check(x.decode('utf8', errors='ignore')):
        return 'Valid'

    return 'Invalid'


def calculate_all_checkpoint_hash_fn(max_thread):
    checkpoints_list = sd_models.checkpoints_list.values()
    with ThreadPoolExecutor(max_workers=max_thread) as executor:
        futures = [executor.submit(checkpoint.calculate_shorthash) for checkpoint in checkpoints_list]
        completed = 0
        for _ in as_completed(futures):
            completed += 1
            print(f"{completed} / {len(checkpoints_list)} ")
        print("Finish calculating hash for all checkpoints")
