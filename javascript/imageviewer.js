// A full size 'lightbox' preview modal shown when left clicking on gallery previews
function closeModal() {
    $("#lightbox").hidden = 1
}

function toggleModal() {
    if ($("#lightbox").hidden)
        showModal(0, $('.gradio-gallery img')?.src)
    else
        closeModal()
}

function showModal(evt, src) {
    if (evt) {
        evt.stopPropagation();
        src = (evt.target || evt.srcElement).src
    }
    const modalImage = $("#modalImage");
    const lb = $("#lightbox");
    modalImage.src = src
    modalZoomSet(modalImage, opts.js_modal_lightbox_initially_zoomed)
    updateModalTileBackground()
    lb.hidden = 0
    lb.focus();

    /* show the save button in modal only on txt2img or img2img tabs
    const tabTxt2Img = $("#tab_txt2img");
    const tabImg2Img = $("#tab_img2img");
    $("#modal_save").style.display = (tabTxt2Img.style.display != "none" || tabImg2Img.style.display != "none") ? "inline" : "none"
    */
}

function negmod(n, m) {
    return ((n % m) + m) % m;
}

// Refresh the tiling background while tile mode (modalImage hidden) is active.
function updateModalTileBackground() {
    const modalImage = $("#modalImage");
    if (modalImage.hidden) {
        $("#lightbox").style.setProperty('background-image', `url(${modalImage.src})`);
    }
}

function updateOnBackgroundChange() {
    const modalImage = $("#modalImage");
    if (modalImage && modalImage.offsetParent) {
        let currentButton = selected_gallery_button();
        let preview = $$('.live-preview > img');
        if (preview.length) {
            // show preview image if available
            modalImage.src = preview[preview.length - 1].src;
        } else if (currentButton?.children?.length && modalImage.src != currentButton.children[0].src) {
            modalImage.src = currentButton.children[0].src;
            updateModalTileBackground();
        }
    }
}

function modalImageSwitch(offset) {
    var galleryButtons = all_gallery_buttons();

    if (galleryButtons.length > 1) {
        var result = selected_gallery_index(galleryButtons);

        if (result != -1) {
            var nextButton = galleryButtons[negmod((result + offset), galleryButtons.length)];
            nextButton.click();
            const modalImage = gradioApp().getElementById("modalImage");
            const modal = $("#lightbox");
            modalImage.src = nextButton.children[0].src;
            updateModalTileBackground();
            setTimeout(function() {
                modal.focus();
            }, 10);
        }
    }
}

function saveImage() {
    const tabTxt2Img = $("#tab_txt2img");
    const tabImg2Img = $("#tab_img2img");
    if (tabTxt2Img.style.display != "none") {
        $("#save_txt2img").click();
    } else if (tabImg2Img.style.display != "none") {
        $("#save_img2img").click();
    } else {
        console.error("missing implementation for saving modal of this type");
    }
}

function modalSaveImage(event) {
    saveImage();
    event.stopPropagation();
}

function modalNextImage(event) {
    modalImageSwitch(1);
    event.stopPropagation();
}

function modalPrevImage(event) {
    modalImageSwitch(-1);
    event.stopPropagation();
}

function modalKeyHandler(event) {
    if (event.ctrlKey || event.metaKey || event.altKey) return
    switch (event.key) {
    case "s":
        saveImage()
        break
    case "ArrowLeft":
        modalPrevImage(event)
        break
    case "ArrowRight":
        modalNextImage(event)
        break
    case "Escape":
        closeModal()
        break
    }
}

function setupImageForLightbox(e) {
    if (e.dataset.modded) {
        return
    }
    e.dataset.modded = true
    e.on('mousedown', function(evt) {
        if (evt.button == 1) {
            open(evt.target.src)
        }
    }, true)

    e.on('click', function(evt) {
        if (!opts.js_modal_lightbox || evt.button != 0) return
        modalZoomSet(_('modalImage'), opts.js_modal_lightbox_initially_zoomed)
        showModal(evt)
    }, true)
}

function modalZoomSet(modalImage, enable) {
    modalImage.classList.toggle('modalImageFullscreen', !!enable);
}

function modalZoomToggle(event) {
    var modalImage = $("#modalImage");
    modalZoomSet(modalImage, !modalImage.classList.contains('modalImageFullscreen'));
    event.stopPropagation();
}

function modalTileImageToggle(event) {
    const modalImage = $("#modalImage");
    const modal = $("#lightbox");
    modalImage.hidden = !modalImage.hidden
    // hidden means tiling
    modal.style.setProperty('background-image', modalImage.hidden ? 'none' : `url(${modalImage.src})`)
    event.stopPropagation()
}

function onProgress(percent, progressText, previewImg) {
    modalProgress.hidden = 0
    modalProgressBar.style.width = percent + '%'
    modalProgressBar.innerText = progressText
    if (percent == 100 && progressText == doneText) {
        let images = $$('.gradio-gallery img')
        if (images.length) {
            images.forEach(setupImageForLightbox)
            modalImage.src = images[0].src
            // updateOnBackgroundChange()
        }
        setTimeout(() => modalProgress.hidden = 1, 777)
    } else if (previewImg) {
        modalImage.src = previewImg
    }
}

let modalProgress, modalProgressBar
document.addEventListener("DOMContentLoaded", function() {
    let modal = createElement('div', 'lightbox', {id: 'lightbox', tabIndex: 0, onclick: closeModal, hidden: 1}, document.body)
    modal.on('keydown', modalKeyHandler, true)
    /*
    let modalControls = createElement('div', 'modalControls gradio-container', modal)
    createElement('span', 'modalZoom', {innerHTML: '🔍', title: "Toggle zoomed view"}, modalControls)
        .on('click', modalZoomToggle, true)
    createElement('span', 'modalTileImage', {innerHTML: '🏁', title: "Preview tiling"}, modalControls)
        .on('click', modalTileImageToggle, true);
    createElement("span", "modalSave", {id: "modal_save", innerHTML: "💾", title: "Save Image(s)"}, modalControls)
        .on("click", modalSaveImage, true)
    createElement('span', 'modalClose', {innerHTML: '✖', title: "Close Modal", onclick: closeModal}, modalControls)
    createElement('a', 'modalPrev', {innerHTML: '◀', tabIndex: 0}, modal)
        .on('click', modalPrevImage, true)
    createElement('a', 'modalNext', {innerHTML: '▶', tabIndex: 0}, modal)
        .on('click', modalNextImage, true);    
    */

    const modalImage = createElement('img', '', {id: 'modalImage'}, modal)
    // Listener lives on the element instead of the window so the non-passive
    // wheel handler (needed for doGenerate's preventDefault) doesn't slow
    // down scrolling over the rest of the page.
    modalImage.on('wheel', e => {
        toggleSeed(e.deltaY < 0)
        doGenerate(e)
    }, {passive: false})

    modalProgress = createElement('div', 'modal-progress', modal)
    modalProgressBar = createElement('div', 'progress-bar', modalProgress)
})

onUiLoaded(function() {
    registerProgressListeners(onProgress)
})
