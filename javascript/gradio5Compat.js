// Gradio 5 renamed the tab DOM: `.tab-nav` -> `.tab-container`, wrapped it in `.tab-wrapper`, and
// keeps a visually-hidden copy of the nav for accessibility. The rest of the webui (style.css,
// extraNetworks.js, uiTab.js, extensions) still looks for the Gradio 3 shape, so restore the old
// class names and a `.selected` button alias here and keep them in sync on every update.

function gradio5FixTabs() {
    for (const wrapper of document.querySelectorAll('.tabs > .tab-wrapper')) {
        const container = wrapper.querySelector(':scope > .tab-container:not(.visually-hidden)');
        if (!container) continue;
        wrapper.classList.add('tab-nav');
        container.classList.add('tab-nav');
        for (const button of container.querySelectorAll(':scope > button')) {
            button.classList.toggle('selected', button.getAttribute('aria-selected') === 'true');
        }
    }
}

onUiLoaded(gradio5FixTabs);
onUiUpdate(gradio5FixTabs);
