// Popup module: the shared modal overlay used across the UI (metadata, prompt
// history, hints, user-metadata editors). Small interface: open / openById /
// close. The global popup / closePopup / popupId names remain as compatibility
// aliases for extensions and Python `_js=` callbacks.

var popupManager = (function () {
    var globalPopup, globalPopupBody
    var storedPopupIds = {}

    function close() {
        if (!globalPopup) return
        globalPopup.style.display = 'none'
    }

    function open(elem) {
        if (!elem) return
        if (!globalPopup) {
            // Gradio 5 renders `<main class="fillable … app">`; the old `.main` class no longer exists.
            var mount = $('.main') || document.querySelector('main') || document.body
            globalPopup = createElement('div', 'global-popup', {onclick: close}, mount)
            createElement('div', 'global-popup-close', {onclick: close, title: 'Close'}, globalPopup)
            globalPopupBody = createElement('div', 'global-popup-inner', {
                onclick: e => e.stopPropagation()
            }, globalPopup)
        }
        globalPopupBody.replaceChildren(elem)
        if (getComputedStyle(elem).display === 'none') elem.style.display = 'flex'
        globalPopup.style.display = 'flex'
    }

    function openById(id) {
        var elem = _(id) || storedPopupIds[id]
        if (!elem) return
        storedPopupIds[id] = elem
        open(elem)
    }

    return {open, openById, close}
})()

function closePopup() {
    return popupManager.close()
}
function popup(elem) {
    return popupManager.open(elem)
}
function popupId(id) {
    return popupManager.openById(id)
}
