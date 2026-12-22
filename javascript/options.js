// Options module: owns the settings-store lifecycle — reading the settings
// textarea, parsing it into the options map, and firing availability/change
// callbacks. `opts` stays a live global projection because extensions and many
// modules read `opts.<name>` directly (see docs/adr/0001).

var opts = {}

var options = (function () {
    var wired = false
    var textareaMode = false
    var lastConfigText = null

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

    // Gradio 5 does not render `gr.Textbox(visible=False)` into the DOM, so the
    // settings JSON has no textarea to observe. Fall back to the serialized value
    // in gradio_config and re-applied whenever the config entry is refreshed.
    function configText() {
        try {
            const cfg = window.gradio_config
            const comp = cfg && cfg.components && cfg.components.find(c => c.props && c.props.elem_id === 'settings_json')
            return comp && comp.props ? comp.props.value : null
        } catch (e) {
            return null
        }
    }

    function bootstrapFromConfig() {
        const text = configText()
        if (text == null) return false
        if (wired && text === lastConfigText) return true
        lastConfigText = text
        apply(parse(text))
        if (!wired) {
            wired = true
            executeCallbacks(optionsAvailableCallbacks)
        }
        executeCallbacks(optionsChangedCallbacks)
        return true
    }

    // Wire the settings textarea: parse once, fire callbacks, and re-parse on
    // every value set (the settings page rewrites the JSON textarea). Under
    // Gradio 5 the hidden textbox is never rendered, so fall back to the
    // serialized value in gradio_config and re-check it on each UI update.
    function bootstrap() {
        if (wired) {
            if (!textareaMode) bootstrapFromConfig()
            return
        }
        const json_elem = _('settings_json')
        if (json_elem == null) {
            bootstrapFromConfig()
            return
        }
        const textarea = json_elem.querySelector('textarea')
        if (textarea == null) {
            bootstrapFromConfig()
            return
        }
        wired = true
        textareaMode = true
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
