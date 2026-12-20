// Options module: owns the settings-store lifecycle — reading the settings
// textarea, parsing it into the options map, and firing availability/change
// callbacks. `opts` stays a live global projection because extensions and many
// modules read `opts.<name>` directly (see docs/adr/0001).

var opts = {}

var options = (function () {
    var wired = false

    function parse(text) {
        try {
            return JSON.parse(text)
        } catch (e) {
            return null
        }
    }

    function apply(value) {
        opts = value || {}
        return opts
    }

    // Wire the settings textarea: parse once, fire callbacks, and re-parse on
    // every value set (the settings page rewrites the JSON textarea).
    function bootstrap() {
        if (wired) return
        const json_elem = _('settings_json')
        if (json_elem == null) return
        const textarea = json_elem.querySelector('textarea')
        if (textarea == null) return
        wired = true

        apply(parse(textarea.value))
        executeCallbacks(optionsAvailableCallbacks)
        executeCallbacks(optionsChangedCallbacks)

        const valueProp = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')
        Object.defineProperty(textarea, 'value', {
            set: function (newValue) {
                const oldValue = valueProp.get.call(textarea)
                valueProp.set.call(textarea, newValue)
                if (oldValue != newValue) {
                    apply(parse(textarea.value))
                }
                executeCallbacks(optionsChangedCallbacks)
            },
            get: function () {
                return valueProp.get.call(textarea)
            }
        })

        json_elem.parentElement.style.display = 'none'
    }

    return {parse, apply, bootstrap}
})()

onAfterUiUpdate(function () {
    options.bootstrap()
})
