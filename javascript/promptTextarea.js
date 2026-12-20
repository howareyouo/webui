// Prompt textarea module: owns the Prompt textarea value and selection, the
// active-textarea registry, the extra-network tag regexes, formatting, and the
// sync back to Python. Callers reach it through this module; the global
// functions at the bottom are compatibility aliases for extensions and for
// Python `_js=` bindings that reference the old names.

var promptTextarea = (function () {
    const trim = s => s.replace(/^ +| +$/g, '')
    const escapeRegExp = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

    const re_extranet = /<([^:^>]+:[^:]+):[\d.]+>(.*)/
    const re_extranet_g = /<([^:^>]+:[^:]+):[\d.]+>/g
    const re_extranet_neg = /\(([^:^>]+:[\d.]+)\)/
    const re_extranet_g_neg = /\(([^:^>]+:[\d.]+)\)/g

    const activeTextareas = {}

    // Format a prompt string: collapse spacing, tidy separators, one segment
    // per comma, one line per newline.
    function format(text) {
        text = text.trim()
        const endComma = text.endsWith(',')
        text = text
            .replaceAll(/ {2,}/g, ' ')
            .replaceAll(/[, ]*:\s*/g, ':')
            .replaceAll(/([(<])[, ]+/g, '$1')
            .replaceAll(/[, ]+([>)])/g, '$1')
            .split('\n')
            .map(s => s
                .split(',')
                .map(trim)
                .filter(Boolean)
                .join(', ')
            ).join(',\n')
        if (endComma) {
            text += ', '
        }
        return text
    }

    // Remove an extra-network tag from a prompt string. Returns the new value
    // and whether anything was removed.
    function removeTag(value, text, isNeg, sep) {
        let m = text.match(isNeg ? re_extranet_neg : re_extranet)
        let replaced = false
        let newValue
        if (m) {
            const extraTextAfterNet = m[2]
            const partToSearch = m[1]
            let foundPos = -1
            newValue = value.replaceAll(isNeg ? re_extranet_g_neg : re_extranet_g, function (found, net, pos) {
                m = found.match(isNeg ? re_extranet_neg : re_extranet)
                if (m[1] == partToSearch) {
                    replaced = true
                    foundPos = pos
                    return ''
                }
                return found
            })
            if (foundPos >= 0) {
                if (extraTextAfterNet && newValue.slice(foundPos, foundPos + extraTextAfterNet.length) == extraTextAfterNet) {
                    newValue = newValue.slice(0, foundPos) + newValue.slice(foundPos + extraTextAfterNet.length)
                }
                if (newValue.slice(foundPos - sep.length, foundPos) == sep) {
                    newValue = newValue.slice(0, foundPos - sep.length) + newValue.slice(foundPos)
                }
            }
        } else {
            newValue = value.replaceAll(new RegExp(`((?:${escapeRegExp(sep)})?${escapeRegExp(text)})`, 'g'), '')
            replaced = (newValue != value)
        }
        return {value: newValue, replaced}
    }

    // Append a segment, honouring the configured separator.
    function append(value, text, sep) {
        const add = trim(sep)
        let val = trim(value)
        if (!val.endsWith(add)) {
            val += add
        }
        val += ' ' + text
        return val
    }

    function formatTextarea(textarea) {
        textarea.value = format(textarea.value)
    }

    function removeTagFromTextarea(textarea, text, isNeg) {
        const res = removeTag(textarea.value, text, isNeg, opts.extra_networks_add_text_separator)
        if (res.replaced) {
            textarea.value = res.value
            return true
        }
        return false
    }

    function insert(text, textarea, isNeg) {
        if (!removeTagFromTextarea(textarea, text, isNeg)) {
            textarea.value = append(textarea.value, text, opts.extra_networks_add_text_separator)
        }
        updateInput(textarea)
    }

    function replaceSelection(textarea, text) {
        textarea.setRangeText(text, textarea.start, textarea.end, 'select')
        textarea.focus()
        textarea.blur()
    }

    function register(tabname, id) {
        const textarea = $(`#${id} textarea`)
        if (!activeTextareas[tabname]) {
            activeTextareas[tabname] = textarea
        }
        textarea.on('focus', function () {
            activeTextareas[tabname] = textarea
        })
        textarea.on('blur', () => {
            textarea.start = textarea.selectionStart
            textarea.end = textarea.selectionEnd
            formatTextarea(textarea)
            updateInput(textarea)
        })
    }

    function active(tabname) {
        return activeTextareas[tabname]
    }

    return {
        activeTextareas,
        format, removeTag, append,
        formatTextarea, removeTagFromTextarea, insert, replaceSelection, register, active,
    }
})()

// Compatibility aliases (extensions and Python `_js=` reference these names).
var activePromptTextarea = promptTextarea.activeTextareas
function formatPrompt(textarea) {
    return promptTextarea.formatTextarea(textarea)
}
function tryToRemoveExtraNetworkFromPrompt(textarea, text, isNeg) {
    return promptTextarea.removeTagFromTextarea(textarea, text, isNeg)
}
function updatePromptArea(text, textarea, isNeg) {
    return promptTextarea.insert(text, textarea, isNeg)
}
function registerPrompt(tabname, id) {
    return promptTextarea.register(tabname, id)
}
