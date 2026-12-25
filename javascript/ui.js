// various functions for interaction with ui.py not large enough to warrant putting them in separate files

function set_theme(theme) {
    var gradioURL = location.href;
    if (!gradioURL.includes('?__theme=')) {
        location.replace(gradioURL + '?__theme=' + theme);
    }
}

window.args_to_array = Array.from; // Compatibility with e.g. extensions that may expect this to be around

function clickTabButton(index) {
    const button = getTabNavButtons('tabs')[index];
    if (button) button.click();
}

function switch_to_txt2img() {
    clickTabButton(0);

    return Array.from(arguments);
}

function switch_to_img2img_tab(no) {
    clickTabButton(1);
    const button = getTabNavButtons(uiIds.tab('img2img').img2img_mode)[no];
    if (button) button.click();
}
function switch_to_img2img() {
    switch_to_img2img_tab(0);
    return Array.from(arguments);
}

function switch_to_sketch() {
    switch_to_img2img_tab(1);
    return Array.from(arguments);
}

function switch_to_inpaint() {
    switch_to_img2img_tab(2);
    return Array.from(arguments);
}

function switch_to_inpaint_sketch() {
    switch_to_img2img_tab(3);
    return Array.from(arguments);
}

function switch_to_extras() {
    clickTabButton(2);

    return Array.from(arguments);
}

function create_tab_index_args(tabId, args) {
    var res = Array.from(args);
    res[0] = get_tab_index(tabId);
    return res;
}

function get_img2img_tab_index() {
    let res = Array.from(arguments);
    res.splice(-2);
    res[0] = get_tab_index(uiIds.tab('img2img').img2img_mode);
    return res;
}

function setSubmitButtonsVisibility(tabname, showInterrupt, showSkip, showInterrupting) {
    const ids = uiIds.tab(tabname);
    _(ids.interrupt).style.display = showInterrupt ? "block" : "none";
    _(ids.skip).style.display = showSkip ? "block" : "none";
    _(ids.interrupting).style.display = showInterrupting ? "block" : "none";
}

function showSubmitButtons(tabname, show) {
    setSubmitButtonsVisibility(tabname, !show, !show, false);
}

function showSubmitInterruptingPlaceholder(tabname) {
    setSubmitButtonsVisibility(tabname, false, true, true);
}

function showRestoreProgressButton(tabname, show) {
    var button = _(uiIds.tab(tabname).restore_progress);
    if (!button) return;
    button.style.setProperty('display', show ? 'flex' : 'none', 'important');
}

function submit() {
    var res = create_submit_args(arguments);
    res[0] = startTask('txt2img', true);
    return res;
}

function submit_txt2img_upscale() {
    var res = submit(...arguments);

    res[2] = selected_gallery_index();

    return res;
}

function submit_img2img() {
    var res = create_submit_args(arguments);
    res[0] = startTask('img2img', true);
    res[1] = get_tab_index(uiIds.tab('img2img').img2img_mode);
    return res;
}

function submit_extras() {
    var res = create_submit_args(arguments);
    res[0] = startTask('extras', false);
    return res;
}

function restoreProgress(tabname) {
    showRestoreProgressButton(tabname, false);

    var ids = uiIds.tab(tabname);
    var id = localGet(tabname + "_task_id");

    if (id) {
        showSubmitInterruptingPlaceholder(tabname);
        requestProgress(id, _(ids.gallery_container), _(ids.gallery), function () {
            showSubmitButtons(tabname, true);
        }, null, 0);
    }

    return id;
}

function restoreProgressTxt2img() {
    return restoreProgress('txt2img');
}

function restoreProgressImg2img() {
    return restoreProgress('img2img');
}


/**
 * Configure the width and height elements on `tabname` to accept
 * pasting of resolutions in the form of "width x height".
 */
function setupResolutionPasting(tabname) {
    var width = $(`#${uiIds.tab(tabname).width} input[type=number]`);
    var height = $(`#${uiIds.tab(tabname).height} input[type=number]`);
    for (const el of [width, height]) {
        el.on('paste', function (event) {
            var pasteData = event.clipboardData.getData('text/plain');
            var parsed = pasteData.match(/^\s*(\d+)\D+(\d+)\s*$/);
            if (parsed) {
                updateInput(width, parsed[1]);
                updateInput(height, parsed[2]);
                event.preventDefault();
            }
        });
    }
}

onUiLoaded(function () {
    showRestoreProgressButton('txt2img', localGet("txt2img_task_id"));
    showRestoreProgressButton('img2img', localGet("img2img_task_id"));
    setupResolutionPasting('txt2img');
    setupResolutionPasting('img2img');
});


function modelmerger() {
    return task.run({ container: _('modelmerger_results_panel') }, arguments);
}


function ask_for_style_name(_, prompt_text, negative_prompt_text) {
    var name_ = prompt('Style name:');
    return [name_, prompt_text, negative_prompt_text];
}

function confirm_clear_prompt(prompt, negative_prompt) {
    return ["", ""]
}


onOptionsChanged(function () {
    var elem = _('sd_checkpoint_hash');
    var sd_checkpoint_hash = opts.sd_checkpoint_hash || "";
    var shorthash = sd_checkpoint_hash.substring(0, 10);

    if (elem && elem.textContent != shorthash) {
        elem.textContent = shorthash;
        elem.title = sd_checkpoint_hash;
        elem.href = "https://google.com/search?q=" + sd_checkpoint_hash;
    }
});

let txt2img_textarea, img2img_textarea = undefined;

function restart_reload() {
    document.body.style.backgroundColor = "var(--background-fill-primary)";
    document.body.innerHTML = '<div style="padding-top:25%;color:#ccc;background:#222;text-align:center;flex:1"><h1>Reloading...</h1></div>'

    var requestPing = function () {
        requestGet("./internal/ping", {}, () => location.reload(), () => setTimeout(requestPing, 500));
    };

    setTimeout(requestPing, 2000);

    return [];
}

// Simulate an `input` DOM event for Gradio Textbox component. Needed after you edit its contents in javascript, otherwise your edits
// will only visible on web page and not sent to python.
function updateInput(el, val) {
    if (typeof el == "string") el = $(el)
    if (el && el.type == "number") {
        // Gradio 5 sliders send `null` for an empty number field, and
        // Slider.preprocess then fails comparing None to the bounds.
        let num = parseFloat(val)
        if (!isFinite(num)) return
        val = String(num)
    }
    if (val != undefined) el.value = val
    let evt = new Event('input', { bubbles: true })
    Object.defineProperty(evt, 'target', { value: el })
    el.dispatchEvent(evt)
}


var desiredCheckpointName = null;
function selectCheckpoint(name) {
    desiredCheckpointName = name;
    _('change_checkpoint').click();
}

function currentImg2imgSourceResolution(w, h, scaleBy) {
    var img = $(`#${uiIds.tab('img2img').img2img_mode} > div:not([style*="display: none"]) img`);
    return img ? [img.naturalWidth, img.naturalHeight, scaleBy] : [0, 0, scaleBy];
}

function updateImg2imgResizeToTextAfterChangingImage() {
    // At the time this is called from gradio, the image has no yet been replaced.
    // There may be a better solution, but this is simple and straightforward so I'm going with it.

    setTimeout(function () {
        _(uiIds.tab('img2img').update_resize_to).click()
    }, 500)

    return []
}


function setRandomSeed(elem_id) {
    var input = $("#" + elem_id + " input");
    if (!input) return [];

    updateInput(input, "-1");
    return [];
}

function switchWidthHeight(tabname) {
    var width = $(`#${uiIds.tab(tabname).width} input[type=number]`);
    var height = $(`#${uiIds.tab(tabname).height} input[type=number]`);
    if (!width || !height) return [];

    var tmp = width.value;
    var tmpH = height.value;
    if (tmp === "" && tmpH !== "") {
        updateInput(width, tmpH);
        return [];
    }
    if (tmpH === "" && tmp !== "") {
        updateInput(height, tmp);
        return [];
    }

    updateInput(width, tmpH);
    updateInput(height, tmp);
    return [];
}


var onEditTimers = {};

// calls func after afterMs milliseconds has passed since the input elem has been edited by user
function onEdit(editId, elem, afterMs, func) {
    var edited = function () {
        var existingTimer = onEditTimers[editId];
        if (existingTimer) clearTimeout(existingTimer);

        onEditTimers[editId] = setTimeout(func, afterMs);
    };

    elem.addEventListener("input", edited);

    return edited;
}
