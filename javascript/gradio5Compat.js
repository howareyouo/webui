// Gradio 5 renamed the tab DOM: `.tab-nav` -> `.tab-container`, wrapped it in `.tab-wrapper`, and
// keeps a visually-hidden copy of the nav for accessibility. The rest of the webui (style.css,
// extraNetworks.js, uiTab.js, extensions) still looks for the Gradio 3 shape, so restore the old
// class names and a `.selected` button alias here and keep them in sync on every update.
//
// Gradio also collapses tabs that do not fit into a "..." overflow menu. It decides that by
// comparing the sum of the tab widths against the width of `.tab-container`, so report a very wide
// container for that one measurement and every tab is always rendered inline.

const gradio5NativeRect = Element.prototype.getBoundingClientRect;

Element.prototype.getBoundingClientRect = function () {
    const rect = gradio5NativeRect.call(this);
    if (this.classList && this.classList.contains('tab-container') && this.closest('.tabs')) {
        return new DOMRect(rect.x, rect.y, 1000000, rect.height);
    }
    return rect;
};

function gradio5TabButtons(container) {
    return container ? [...container.querySelectorAll(':scope > button')] : [];
}

// The visually-hidden buttons have no click handler of their own. Forward their clicks to the
// real tab button at the same index: the settings sidebar displays this copy, and script code
// (extensions, tests) may click it directly.
function gradio5ForwardHiddenTabClick(event) {
    const container = event.currentTarget;
    const button = event.target.closest ? event.target.closest('button') : null;
    if (!button || !container.contains(button)) return;

    const wrapper = container.closest('.tab-wrapper');
    const real = wrapper ? wrapper.querySelector(':scope > .tab-container:not(.visually-hidden)') : null;
    const target = gradio5TabButtons(real)[gradio5TabButtons(container).indexOf(button)];
    if (target && target.style.display !== 'none') target.click();
}

function gradio5FixTabWrapper(wrapper) {
    const hidden = wrapper.querySelector(':scope > .tab-container.visually-hidden');
    const real = wrapper.querySelector(':scope > .tab-container:not(.visually-hidden)');
    if (!hidden || !real) return;

    wrapper.classList.add('tab-nav');
    real.classList.add('tab-nav');

    const hiddenButtons = gradio5TabButtons(hidden);
    const realButtons = gradio5TabButtons(real);

    realButtons.forEach((button) => {
        button.classList.toggle('selected', button.getAttribute('aria-selected') === 'true');
    });
    hiddenButtons.forEach((button, index) => {
        const selected = realButtons[index] && realButtons[index].getAttribute('aria-selected') === 'true';
        button.classList.toggle('selected', !!selected);
    });

    if (hidden.dataset.gradio5Delegated !== '1') {
        hidden.dataset.gradio5Delegated = '1';
        hidden.addEventListener('click', gradio5ForwardHiddenTabClick);
    }

    gradio5SyncOnSelection(real);
}

// Tab switching only toggles aria-selected and inline display, which the global childList
// observer does not see, so re-run the sync when the real nav is clicked or selects a tab.
function gradio5SyncOnSelection(real) {
    if (!real.gradio5ClickSync) {
        real.gradio5ClickSync = true;
        real.addEventListener('click', function () {
            gradio5ScheduleFix(real.closest('.tab-wrapper'));
        });
    }

    if (!real.gradio5SelectionObserver && typeof MutationObserver !== 'undefined') {
        real.gradio5SelectionObserver = new MutationObserver(function () {
            gradio5ScheduleFix(real.closest('.tab-wrapper'));
        });
        real.gradio5SelectionObserver.observe(real, {subtree: true, attributes: true, attributeFilter: ['aria-selected']});
    }
}

function gradio5ScheduleFix(wrapper) {
    if (!wrapper || wrapper.gradio5FixQueued) return;
    wrapper.gradio5FixQueued = true;
    setTimeout(function () {
        wrapper.gradio5FixQueued = false;
        gradio5FixTabWrapper(wrapper);
    }, 0);
}

function gradio5FixTabs() {
    for (const wrapper of document.querySelectorAll('.tabs > .tab-wrapper')) {
        gradio5FixTabWrapper(wrapper);
    }
}

onUiLoaded(gradio5FixTabs);
onUiUpdate(gradio5FixTabs);
