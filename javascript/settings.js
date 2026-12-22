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
    var editTextarea = $('#settings_search input[type="text"], #settings_search input:not([type])').first();
    if (!editTextarea || !editTextarea.length) editTextarea = $('#settings_search input').first();
    var buttonShowAllPages = _('settings_show_all_pages');
    var settings_tabs = $('#settings > .tab-wrapper').length ? $('#settings > .tab-wrapper').first() : $('#settings div').first();

    if (editTextarea && editTextarea.length) {
        onEdit('settingsSearch', editTextarea, 250, function() {
            var searchText = (editTextarea.val() || "").trim().toLowerCase();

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

    if (settings_tabs && settings_tabs.length && edit && edit.length) {
        settings_tabs.prepend(edit)
    }
    if (buttonShowAllPages) {
        buttonShowAllPages.addEventListener("click", settingsShowAllTabs);
    }
});


onOptionsChanged(function() {
    if ($('#settings .settings-category')) return;
    if (!opts._categories) return;

    var sidebar = $('#settings > .tab-wrapper > .visually-hidden') || $('#settings .tab-container:not(.visually-hidden)');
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

// Gradio 5's visually-hidden tab buttons are pure text with no click handler; the real
// tab switching lives on the `.overflow-dropdown` buttons. Delegate clicks from the
// sidebar container to the dropdown button with the same label and mirror its
// `.selected` state back on every update.
function gradio5SyncSettingsSidebar() {
    var wrapper = $('#settings > .tab-wrapper')
    if (!wrapper) return
    var sidebar = $('.visually-hidden', wrapper)
    var dropdown = $('.overflow-menu > .overflow-dropdown', wrapper)
    if (!sidebar || !dropdown) return

    if (sidebar.dataset.g5delegated !== '1') {
        sidebar.dataset.g5delegated = '1'
        sidebar.addEventListener('click', function(e) {
            var btn = e.target && e.target.closest ? e.target.closest('button') : null
            if (!btn || !sidebar.contains(btn)) return
            var label = btn.textContent.trim()
            var wrapper = btn.closest('.tab-wrapper')
            var buttons = wrapper ? $$('.overflow-menu > .overflow-dropdown > button', wrapper) : []
            for (var i = 0; i < buttons.length; i++) {
                if (buttons[i].textContent.trim() === label) {
                    buttons[i].dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}))
                    break
                }
            }
        })
    }

    var ddButtons = $$('> button', dropdown)
    var vhButtons = $$('> button', sidebar)
    var selectedLabel = null
    for (var i = 0; i < ddButtons.length; i++) {
        if (ddButtons[i].classList.contains('selected')) { selectedLabel = ddButtons[i].textContent.trim(); break }
    }
    vhButtons.forEach(function(btn) {
        var sel = btn.textContent.trim() === selectedLabel
        var has = btn.classList.contains('selected')
        if (sel && !has) btn.classList.add('selected')
        else if (!sel && has) btn.classList.remove('selected')
    })
}

function gradio5SettingsSidebarInit() {
    gradio5SyncSettingsSidebar()
}

onUiLoaded(gradio5SettingsSidebarInit)
onUiUpdate(gradio5SyncSettingsSidebar)
onAfterUiUpdate(gradio5SyncSettingsSidebar)
setTimeout(gradio5SettingsSidebarInit, 0)
// Gradio 5 renders closed tabs lazily, so the settings sidebar may appear after
// uiLoaded / uiUpdate callbacks already fired; watch the DOM for it.
if (typeof MutationObserver !== 'undefined' && typeof document !== 'undefined') {
    new MutationObserver(gradio5SyncSettingsSidebar).observe(document.documentElement, {childList: true, subtree: true})
}
