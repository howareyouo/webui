
// Storage may be unavailable (blocked cookies, some privacy modes); degrade
// gracefully instead of breaking callers during init.
function localSet(k, v) {
    try {
        localStorage.setItem(k, v)
    } catch (e) {}
}

function localGet(k, def = '') {
    try {
        let v = localStorage.getItem(k)
        if (v === null) v = def
        return v
    } catch (e) {
        return def
    }
}

function localRemove(k) {
    try {
        return localStorage.removeItem(k)
    } catch (e) {}
}
