// Prompt analyzer dialog: close button, apply buttons (write the optimized
// positive/negative prompt back into the txt2img textareas), and keeping the
// textareas in sync with Gradio's Python state.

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
        const root = document.querySelector('#txt2img_prompt_analyze_output');
        if (!root) return;
        const ids = uiIds.tab('txt2img');
        const blocks = root.querySelectorAll('.prompt-analyze-optimized-block');
        let applied = false;
        for (const block of blocks) {
            const section = block.dataset.section === 'neg' ? 'neg' : 'pos';
            const optimized = block.querySelector('.prompt-analyze-optimized');
            const textarea = document.querySelector(`#${section === 'neg' ? ids.neg_prompt : ids.prompt} textarea`);
            if (!optimized || !textarea) continue;
            updateInput(textarea, optimized.textContent);
            applied = true;
        }
        if (applied && typeof update_txt2img_tokens === 'function') update_txt2img_tokens();
        return;
    }
}, true);
