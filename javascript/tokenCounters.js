let promptTokenCountUpdateFunctions = {};

function updateTabTokens(tabname, args) {
    update_token_counter(tabname + "_token_button");
    update_token_counter(tabname + "_negative_token_button");
    return args.length == 2 ? args[0] : args;
}

function update_txt2img_tokens(...args) {
    // Called from Gradio
    return updateTabTokens('txt2img', args);
}

function update_img2img_tokens(...args) {
    // Called from Gradio
    return updateTabTokens('img2img', args);
}

function update_token_counter(button_id) {
    promptTokenCountUpdateFunctions[button_id]?.()
}


function recalculatePromptTokens(name) {
    promptTokenCountUpdateFunctions[name]?.()
}

function recalculate_prompts_txt2img() {
    // Called from Gradio
    const ids = uiIds.tab('txt2img');
    recalculatePromptTokens(ids.prompt);
    recalculatePromptTokens(ids.neg_prompt);
    return Array.from(arguments);
}

function recalculate_prompts_img2img() {
    // Called from Gradio
    const ids = uiIds.tab('img2img');
    recalculatePromptTokens(ids.prompt);
    recalculatePromptTokens(ids.neg_prompt);
    return Array.from(arguments);
}

function setupTokenCounting(id, id_counter, id_button) {
    var prompt = _(id);
    var counter = _(id_counter);
    var textarea = $(`#${id} textarea`);

    if (!prompt || !counter || !textarea) {
        return;
    }

    if (counter.parentElement == prompt.parentElement) {
        return;
    }

    prompt.before(counter)
    prompt.parentElement.style.position = "relative";

    var func = onEdit(id, textarea, 800, function() {
        if (counter.classList.contains("token-counter-visible")) {
            _(id_button)?.click();
        }
    });
    promptTokenCountUpdateFunctions[id] = func;
    promptTokenCountUpdateFunctions[id_button] = func;
}

function toggleTokenCountingVisibility(id, id_counter, id_button) {
    var counter = _(id_counter);
    if (!counter) return;

    counter.style.display = opts.disable_token_counters ? "none" : "block";
    counter.classList.toggle("token-counter-visible", !opts.disable_token_counters);
}

function runCodeForTokenCounters(fun) {
    const txt2img = uiIds.tab('txt2img');
    const img2img = uiIds.tab('img2img');
    fun(txt2img.prompt, txt2img.token_counter, txt2img.token_button);
    fun(txt2img.neg_prompt, txt2img.negative_token_counter, txt2img.negative_token_button);
    fun(img2img.prompt, img2img.token_counter, img2img.token_button);
    fun(img2img.neg_prompt, img2img.negative_token_counter, img2img.negative_token_button);
}

onUiLoaded(function() {
    runCodeForTokenCounters(setupTokenCounting);
});

onOptionsChanged(function() {
    runCodeForTokenCounters(toggleTokenCountingVisibility);
});
