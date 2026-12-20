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
        if (!globalPopup) {
            globalPopup = createElement('div', 'global-popup', {onclick: close}, $('.main'))
            createElement('div', 'global-popup-close', {onclick: close, title: 'Close'}, globalPopup)
            globalPopupBody = createElement('div', 'global-popup-inner', {
                onclick: e => e.stopPropagation()
            }, globalPopup)
        }
        globalPopupBody.replaceChildren(elem)
        globalPopup.style.display = 'flex'
    }

    function openById(id) {
        if (!storedPopupIds[id]) {
            storedPopupIds[id] = _(id)
        }
        open(storedPopupIds[id])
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
