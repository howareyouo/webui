// various functions for interaction with ui.py not large enough to warrant putting them in separate files

function set_theme(theme) {
    var gradioURL = location.href;
    if (!gradioURL.includes('?__theme=')) {
        location.replace(gradioURL + '?__theme=' + theme);
    }
}

function all_gallery_buttons() {
    var content = getActiveTabContent();
    var allGalleryButtons = content ? $$('.gradio-gallery .thumbnails .thumbnail-small', content) : [];
    var visibleGalleryButtons = [];
    allGalleryButtons.forEach(function (elem) {
        if (elem.parentElement.offsetParent) {
            visibleGalleryButtons.push(elem);
        }
    });
    return visibleGalleryButtons;
}

function selected_gallery_button(buttons = all_gallery_buttons()) {
    return buttons.find(elem => elem.classList.contains('selected')) ?? null;
}

function selected_gallery_index(buttons = all_gallery_buttons()) {
    return buttons.findIndex(elem => elem.classList.contains('selected'));
}

function gallery_container_buttons(gallery_container) {
    return gradioApp().querySelectorAll(`#${gallery_container} .thumbnail-item.thumbnail-small`);
}

function selected_gallery_index_id(gallery_container) {
    return Array.from(gallery_container_buttons(gallery_container)).findIndex(elem => elem.classList.contains('selected'));
}

function extract_image_from_gallery(gallery) {
    if (gallery.length == 0) {
        return [null];
    }
    if (gallery.length == 1) {
        return [gallery[0]];
    }

    var index = selected_gallery_index();
    if (index < 0 || index >= gallery.length) {
        // Use the first image in the gallery as the default
        index = 0;
    }
    return [gallery[index]];
}

window.args_to_array = Array.from; // Compatibility with e.g. extensions that may expect this to be around

function switch_to_txt2img() {
    $('#tabs').one('button').click();

    return Array.from(arguments);
}

function switch_to_img2img_tab(no) {
    $('#tabs').all('button')[1].click();
    _('mode_img2img').all('button')[no].click();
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
    $('#tabs').querySelectorAll('button')[2].click();

    return Array.from(arguments);
}

function get_tab_index(tabId) {
    let buttons = _(tabId).querySelector('div').querySelectorAll('button');
    for (let i = 0; i < buttons.length; i++) {
        if (buttons[i].classList.contains('selected')) {
            return i;
        }
    }
    return 0;
}

function create_tab_index_args(tabId, args) {
    var res = Array.from(args);
    res[0] = get_tab_index(tabId);
    return res;
}

function get_img2img_tab_index() {
    let res = Array.from(arguments);
    res.splice(-2);
    res[0] = get_tab_index('mode_img2img');
    return res;
}

function create_submit_args(args) {
    var res = Array.from(args);

    // As it is currently, txt2img and img2img send back the previous output args (txt2img_gallery, generation_info, html_info) whenever you generate a new image.
    // This can lead to uploading a huge gallery of previously generated images, which leads to an unnecessary delay between submitting and beginning to generate.
    // I don't know why gradio is sending outputs along with inputs, but we can prevent sending the image gallery here, which seems to be an issue for some.
    // If gradio at some point stops sending outputs, this may break something
    if (Array.isArray(res[res.length - 3])) {
        res[res.length - 3] = null;
    }

    return res;
}

function setSubmitButtonsVisibility(tabname, showInterrupt, showSkip, showInterrupting) {
    _(tabname + '_interrupt').style.display = showInterrupt ? "block" : "none";
    _(tabname + '_skip').style.display = showSkip ? "block" : "none";
    _(tabname + '_interrupting').style.display = showInterrupting ? "block" : "none";
}

function showSubmitButtons(tabname, show) {
    setSubmitButtonsVisibility(tabname, !show, !show, false);
}

function showSubmitInterruptingPlaceholder(tabname) {
    setSubmitButtonsVisibility(tabname, false, true, true);
}

function showRestoreProgressButton(tabname, show) {
    var button = _(tabname + "_restore_progress");
    if (!button) return;
    button.style.setProperty('display', show ? 'flex' : 'none', 'important');
}

// Starts a task for the given tab and returns its task id. When restoreProgress
// is set, the task id is persisted so generation can be restored after a reload.
function startTask(tabname, restoreProgress) {
    showSubmitButtons(tabname, false);

    var id = randomId();

    if (restoreProgress) {
        localSet(tabname + "_task_id", id);
    }

    requestProgress(id, _(tabname + '_gallery_container'), _(tabname + '_gallery'), function () {
        showSubmitButtons(tabname, true);
        if (restoreProgress) {
            localRemove(tabname + "_task_id");
            showRestoreProgressButton(tabname, false);
        }
    });

    return id;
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
    res[1] = get_tab_index('mode_img2img');
    return res;
}

function submit_extras() {
    var res = create_submit_args(arguments);
    res[0] = startTask('extras', false);
    return res;
}

function restoreProgress(tabname) {
    showRestoreProgressButton(tabname, false);

    var id = localGet(tabname + "_task_id");

    if (id) {
        showSubmitInterruptingPlaceholder(tabname);
        requestProgress(id, _(tabname + '_gallery_container'), _(tabname + '_gallery'), function () {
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
    var width = $(`#${tabname}_width input[type=number]`);
    var height = $(`#${tabname}_height input[type=number]`);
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
    var id = randomId();
    requestProgress(id, _('modelmerger_results_panel'), null, function () { });

    var res = create_submit_args(arguments);
    res[0] = id;
    return res;
}


function ask_for_style_name(_, prompt_text, negative_prompt_text) {
    var name_ = prompt('Style name:');
    return [name_, prompt_text, negative_prompt_text];
}

function confirm_clear_prompt(prompt, negative_prompt) {
    return ["", ""]
}


var opts = {};
onAfterUiUpdate(function () {
    if (Object.keys(opts).length != 0) return;

    var json_elem = _('settings_json');
    if (json_elem == null) return;

    var textarea = json_elem.querySelector('textarea');
    var jsdata = textarea.value;
    opts = JSON.parse(jsdata);

    executeCallbacks(optionsAvailableCallbacks); /*global optionsAvailableCallbacks*/
    executeCallbacks(optionsChangedCallbacks); /*global optionsChangedCallbacks*/

    Object.defineProperty(textarea, 'value', {
        set: function (newValue) {
            var valueProp = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');
            var oldValue = valueProp.get.call(textarea);
            valueProp.set.call(textarea, newValue);

            if (oldValue != newValue) {
                opts = JSON.parse(textarea.value);
            }

            executeCallbacks(optionsChangedCallbacks);
        },
        get: function () {
            var valueProp = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');
            return valueProp.get.call(textarea);
        }
    });

    json_elem.parentElement.style.display = "none";
});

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
    var img = $('#mode_img2img > div[style="display: block;"] img');
    return img ? [img.naturalWidth, img.naturalHeight, scaleBy] : [0, 0, scaleBy];
}

function updateImg2imgResizeToTextAfterChangingImage() {
    // At the time this is called from gradio, the image has no yet been replaced.
    // There may be a better solution, but this is simple and straightforward so I'm going with it.

    setTimeout(function () {
        _('img2img_update_resize_to').click()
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
    var width = $("#" + tabname + "_width input[type=number]");
    var height = $("#" + tabname + "_height input[type=number]");
    if (!width || !height) return [];

    var tmp = width.value;

    updateInput(width, height.value);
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
