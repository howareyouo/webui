let settingsExcludeTabsFromShowAll = {
    settings_tab_defaults: 1,
    settings_tab_sysinfo: 1,
    settings_tab_actions: 1,
    settings_tab_licenses: 1,
};

function settingsShowAllTabs() {
    $$('#settings > div').forEach(function(elem) {
        if (settingsExcludeTabsFromShowAll[elem.id]) return
        elem.style.display = "block"
    });
}

function settingsShowOneTab() {
    var btn = $('#settings_show_one_page');
    if (btn) btn.click();
}

onUiLoaded(function() {
    var edit = $('#settings_search');
    var editTextarea = $('#settings_search input[type="text"], #settings_search input:not([type])');
    if (!editTextarea) editTextarea = $('#settings_search input');
    var settings_tabs = $('#settings > .tab-wrapper') || $('#settings div');

    if (editTextarea) {
        onEdit('settingsSearch', editTextarea, 250, function() {
            var searchText = (editTextarea.value || "").trim().toLowerCase();

            $$('#settings > div[id^=settings_] div[id^=column_settings_] > *').forEach(function(elem) {
                var visible = elem.textContent.trim().toLowerCase().indexOf(searchText) != -1;
                elem.style.display = visible ? "" : "none";
            });

            if (searchText != "") {
                settingsShowAllTabs();
            } else {
                settingsShowOneTab();
            }
        });
    }

    if (settings_tabs && edit) {
        settings_tabs.prepend(edit)
    }
});


onOptionsChanged(function() {
    if ($('#settings .settings-category')) return;
    if (!opts._categories) return;

    var sidebar = $('#settings > .tab-wrapper > .visually-hidden') || $('#settings .tab-container:not(.visually-hidden)');
    var wrapper = $('#settings > .tab-wrapper');
    if (wrapper && typeof gradio5FixTabWrapper === 'function') gradio5FixTabWrapper(wrapper)
    var sectionMap = {};
    $$('button', sidebar).forEach(function(x) {
        sectionMap[x.textContent.trim()] = x;
    });

    opts._categories.forEach(function(x) {
        var section = localization[x[0]] ?? x[0];
        var category = localization[x[1]] ?? x[1];

        var sectionElem = sectionMap[section];
        if (!sectionElem) return;

        var span = createElement('SPAN', 'settings-category', {textContent: category})
        sectionElem.insertAdjacentElement('beforebegin', span)
    })
})

// Gradio 5's settings sidebar is the visually-hidden tab copy; gradio5Compat.js forwards its
// clicks to the real tab buttons and keeps its `.selected` state in sync.
function gradio5SettingsSidebarInit() {
    var wrapper = $('#settings > .tab-wrapper')
    if (wrapper && typeof gradio5FixTabWrapper === 'function') gradio5FixTabWrapper(wrapper)
}

onUiLoaded(gradio5SettingsSidebarInit)
onAfterUiUpdate(gradio5SettingsSidebarInit)
setTimeout(gradio5SettingsSidebarInit, 0)
// Gradio 5 renders closed tabs lazily, so the settings sidebar may appear after
// uiLoaded / uiUpdate callbacks already fired; watch the DOM for it.
if (typeof MutationObserver !== 'undefined' && typeof document !== 'undefined') {
    new MutationObserver(gradio5SettingsSidebarInit).observe(document.documentElement, {childList: true, subtree: true})
}
