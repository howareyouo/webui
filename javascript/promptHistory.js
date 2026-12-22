document.addEventListener('click', async function (event) {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    if (!target) return;

    if (target.closest('.prompt-history-close')) {
        closePopup();
        return;
    }

    function updateHistoryContent(result) {
        const contentEl = document.querySelector('#txt2img_prompt_history_content');
        if (!contentEl || !result || !result.data) return;
        const listEl = contentEl.querySelector('.prompt-history-list');
        const scrollTop = listEl ? listEl.scrollTop : 0;
        contentEl.innerHTML = result.data[0];
        const newListEl = contentEl.querySelector('.prompt-history-list');
        if (newListEl) newListEl.scrollTop = scrollTop;
    }

    const pinBtn = target.closest('.prompt-history-pin');
    if (pinBtn) {
        event.stopPropagation();
        event.preventDefault();
        const index = parseInt(pinBtn.dataset.index, 10);
        try {
            const response = await fetch('/gradio_api/run/prompt_history_pin', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ data: [index] }),
            });
            if (!response.ok) return;
            const pinned = pinBtn.classList.toggle('pinned');
            pinBtn.title = pinned ? 'Unpin' : 'Pin';
            pinBtn.setAttribute('aria-label', pinBtn.title);
            const item = pinBtn.closest('.prompt-history-item');
            if (item) item.classList.toggle('pinned', pinned);
        } catch (e) {
            console.error('Failed to pin prompt history item:', e);
        }
        return;
    }

    const deleteBtn = target.closest('.prompt-history-delete');
    if (deleteBtn) {
        event.stopPropagation();
        event.preventDefault();
        const index = parseInt(deleteBtn.dataset.index, 10);
        try {
            const response = await fetch('/gradio_api/run/prompt_history_delete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ data: [index] }),
            });
            const result = await response.json();
            updateHistoryContent(result);
        } catch (e) {
            console.error('Failed to delete prompt history item:', e);
        }
        return;
    }

    const item = target.closest('.prompt-history-item');
    if (!item) return;

    item.parentElement.querySelectorAll('.prompt-history-item.selected').forEach(function (selected) {
        selected.classList.remove('selected');
    });
    item.classList.add('selected');
}, true); // capture phase: fires before global-popup-inner's stopPropagation

document.addEventListener('dblclick', function (event) {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    if (!target) return;

    if (target.closest('.prompt-history-pin') || target.closest('.prompt-history-delete')) return;

    const item = target.closest('.prompt-history-item');
    if (!item) return;

    event.preventDefault();

    const promptText = item.querySelector('.prompt-history-text');
    const promptTextarea = document.querySelector(`#${uiIds.tab('txt2img').prompt} textarea`);
    if (!promptText || !promptTextarea) return;

    updateInput(promptTextarea, promptText.textContent);

    const negativeText = item.querySelector('.prompt-history-negative-text');
    const negativeTextarea = document.querySelector(`#${uiIds.tab('txt2img').neg_prompt} textarea`);
    if (negativeTextarea) {
        updateInput(negativeTextarea, negativeText ? negativeText.textContent : "");
    }

    update_txt2img_tokens();
    closePopup();
});
