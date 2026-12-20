// Gallery module: owns the DOM vocabulary for result thumbnails and selection
// over them, so the three selector dialects that used to be scattered across
// ui.js, imageviewer.js, notification.js and generationParams.js live in one
// place. The global helper names remain as compatibility aliases for Python
// `_js=` callers (e.g. selected_gallery_index()).

var gallery = (function () {
    function all() {
        const content = getActiveTabContent()
        const allGalleryButtons = content ? $$('.gradio-gallery .thumbnails .thumbnail-small', content) : []
        const visibleGalleryButtons = []
        allGalleryButtons.forEach(function (elem) {
            if (elem.parentElement.offsetParent) {
                visibleGalleryButtons.push(elem)
            }
        })
        return visibleGalleryButtons
    }

    function selectedButton(buttons) {
        buttons = buttons || all()
        return buttons.find(elem => elem.classList.contains('selected')) ?? null
    }

    function selectedIndex(buttons) {
        buttons = buttons || all()
        return buttons.findIndex(elem => elem.classList.contains('selected'))
    }

    function containerButtons(container) {
        return gradioApp().querySelectorAll(`#${container} .thumbnail-item.thumbnail-small`)
    }

    function selectedButtonId(container) {
        return Array.from(containerButtons(container)).findIndex(elem => elem.classList.contains('selected'))
    }

    // Which index to treat as current, given the gallery length and the
    // selected index. -1 means "no image" (empty gallery).
    function pickIndex(length, selected) {
        if (length === 0) return -1
        if (length === 1) return 0
        if (selected < 0 || selected >= length) return 0
        return selected
    }

    function extractImage(g) {
        if (g.length === 0) {
            return [null]
        }
        if (g.length === 1) {
            return [g[0]]
        }
        return [g[pickIndex(g.length, selectedIndex())]]
    }

    return {all, selectedButton, selectedIndex, containerButtons, selectedButtonId, pickIndex, extractImage}
})()

function all_gallery_buttons() {
    return gallery.all()
}
function selected_gallery_button(buttons) {
    return gallery.selectedButton(buttons)
}
function selected_gallery_index(buttons) {
    return gallery.selectedIndex(buttons)
}
function gallery_container_buttons(gallery_container) {
    return gallery.containerButtons(gallery_container)
}
function selected_gallery_index_id(gallery_container) {
    return gallery.selectedButtonId(gallery_container)
}
function extract_image_from_gallery(g) {
    return gallery.extractImage(g)
}
