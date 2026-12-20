document.addEventListener('click', function (event) {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    if (!target) return;

    if (target.closest('.prompt-history-close')) {
        closePopup();
        return;
    }

    const item = target.closest('.prompt-history-item');
    if (!item) return;

    item.parentElement.querySelectorAll('.prompt-history-item.selected').forEach(function (selected) {
        selected.classList.remove('selected');
    });
    item.classList.add('selected');
});

document.addEventListener('dblclick', function (event) {
    const target = event.target instanceof Element ? event.target : event.target.parentElement;
    if (!target) return;

    const item = target.closest('.prompt-history-item');
    if (!item) return;

    event.preventDefault();

    const promptText = item.querySelector('.prompt-history-text');
    const promptTextarea = document.querySelector('#txt2img_prompt textarea');
    if (!promptText || !promptTextarea) return;

    updateInput(promptTextarea, promptText.textContent);

    const negativeText = item.querySelector('.prompt-history-negative-text');
    const negativeTextarea = document.querySelector('#txt2img_neg_prompt textarea');
    if (negativeTextarea) {
        updateInput(negativeTextarea, negativeText ? negativeText.textContent : "");
    }

    update_txt2img_tokens();
    closePopup();
});
