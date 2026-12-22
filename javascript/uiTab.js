// Which top-level UI tab is active, and the id conventions that map a tab to its elements.

/** Label of the active top-level tab; kept as a global for scripts and extensions that read it. */
var uiCurrentTab = null;
var uiTabChangeCallbacks = [];

/**
 * Get the active top-level tab.
 * @returns {{label: string, id: string, content: Element|null, button: Element} | null} null while the UI has no tabs
 */
function getActiveTab() {
    const button = getUICurrentTab();
    if (!button) return null;

    const label = button.textContent.trim();
    const content = getActiveTabContent();

    return {label, content, id: content?.id || `tab_${label.toLowerCase()}`, button};
}

/** Get the currently selected top-level UI tab button (e.g. the button that says "Extras"). */
function getUICurrentTab() {
    return $('#tabs > .tab-wrapper > .tab-container[role=tablist] > button.selected');
}

/** Get the first currently visible top-level UI tab content (e.g. the div hosting the "txt2img" UI). */
function getActiveTabContent() {
    return $('#tabs > .tabitem:not([style*="display: none"])');
}

/** Get the content element of the active top-level tab. */
function getUICurrentTabContent() {
    return getActiveTabContent();
}

/**
 * Register a callback to be called with the active tab whenever the active tab changes.
 */
function onTabChange(callback) {
    uiTabChangeCallbacks.push(callback);
}

/**
 * Whether the tab is one of the generation tabs, txt2img or img2img.
 */
function isGenerateTab(tab) {
    return !!tab && (tab.id === 'tab_txt2img' || tab.id === 'tab_img2img');
}

/**
 * Build the id of an element belonging to a tab: tabElemId(tab, 'seed') -> 'txt2img_seed'.
 */
function tabElemId(tab, suffix) {
    return tab ? `${tab.id.substring(4)}_${suffix}` : null;
}

/** Direct tab-nav buttons of a Tabs element (Gradio 5 wraps them in `.tab-wrapper`). */
function getTabNavButtons(tabId) {
    const container = $(`#${tabId} > .tab-wrapper > .tab-container[role=tablist]`);
    return container ? [...container.querySelectorAll(':scope > button')] : [];
}

/**
 * Get the selected sub-tab index for a tab (e.g. the selected mode in 'mode_img2img').
 */
function getTabIndex(tabId) {
    const index = getTabNavButtons(tabId).findIndex(button => button.classList.contains('selected') || button.getAttribute('aria-selected') === 'true');
    return Math.max(index, 0);
}

// The global MutationObserver in script.js reports every DOM change batch here; this replaces the
// active-tab bookkeeping that used to live in its callback, so no second observer or timer is added.
onUiUpdate(function() {
    const label = getUICurrentTab()?.textContent.trim();
    if (!label || label === uiCurrentTab) return;

    uiCurrentTab = label;
    executeCallbacks(uiTabChangeCallbacks, getActiveTab());
});

/** Compatibility with extensions still using the names from before commit 0f442cf. */
function get_uiCurrentTab() {
    return getUICurrentTab();
}

/** Compatibility with extensions still using the names from before commit 0f442cf. */
function get_uiCurrentTabContent() {
    return getUICurrentTabContent();
}

/** Compatibility with extensions still using the callback registration name from before uiTab.js. */
function onUiTabChange(callback) {
    onTabChange(callback);
}

/** Compatibility alias; ui.js callers and extensions use get_tab_index. */
function get_tab_index(tabId) {
    return getTabIndex(tabId);
}
