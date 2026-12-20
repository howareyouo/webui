// Prompt analyzer dialog: close button, apply button (writes the optimized
// prompt back into the txt2img prompt textarea), and keeping the textarea in
// sync with Gradio's Python state.

document.addEventListener('click', async function (event) {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    if (!target) return;

    if (target.closest('.prompt-analyze-close')) {
        closePopup();
        return;
    }

    const applyBtn = target.closest('.prompt-analyze-apply');
    if (applyBtn) {
        event.stopPropagation();
        event.preventDefault();
        const optimized = document.querySelector('#txt2img_prompt_analyze_output .prompt-analyze-optimized');
        const promptTextarea = document.querySelector('#txt2img_prompt textarea');
        if (!optimized || !promptTextarea) return;

        updateInput(promptTextarea, optimized.textContent);
        if (typeof update_txt2img_tokens === 'function') update_txt2img_tokens();
        closePopup();
        return;
    }
}, true);
