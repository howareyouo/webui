// attaches listeners to the txt2img and img2img galleries to update displayed generation param text when the image changes

let txt2img_gallery, img2img_gallery, modal = undefined;
onAfterUiUpdate(function() {
    // Re-attach when gradio has replaced the gallery element since the last attach.
    if (!txt2img_gallery?.isConnected) {
        txt2img_gallery = attachGalleryListeners("txt2img");
    }
    if (!img2img_gallery?.isConnected) {
        img2img_gallery = attachGalleryListeners("img2img");
    }
    if (!modal) {
        modal = _('lightbox');
        modalObserver.observe(modal, {attributes: true, attributeFilter: ['style']});
    }
});

let modalObserver = new MutationObserver(function(mutations) {
    const tab = getActiveTab();
    if (!isGenerateTab(tab)) return;

    mutations.forEach(function(mutationRecord) {
        if (mutationRecord.target.style.display === 'none') {
            _(uiIds.tab(tab.id.substring(4)).generation_info_button)?.click();
        }
    });
});

function attachGalleryListeners(tab_name) {
    var gallery = $(`#${uiIds.tab(tab_name).gallery}`);
    gallery?.addEventListener('click', () => _(tab_name + "_generation_info_button").click());
    gallery?.addEventListener('keydown', (e) => {
        if (e.key == 'ArrowLeft' || e.key == 'ArrowRight') { // left or right arrow
            _(tab_name + "_generation_info_button").click();
        }
    });
    return gallery;
}
