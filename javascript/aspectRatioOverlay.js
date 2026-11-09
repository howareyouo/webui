
let currentWidth = null;
let currentHeight = null;
let arFrameTimeout = null;

function dimensionChange(e, is_width, is_height) {

    if (is_width) {
        currentWidth = e.target.value * 1.0;
    }
    if (is_height) {
        currentHeight = e.target.value * 1.0;
    }

    if (getActiveTab()?.label !== "img2img") {
        return;
    }

    var tabIndex = get_tab_index('mode_img2img');
    var imageSelectors = [
        '#img2img_image div[data-testid=image] img',
        '#img2img_sketch div[data-testid=image] img',
        '#img2maskimg div[data-testid=image] img',
        '#inpaint_sketch div[data-testid=image] img',
    ];
    var imageSelector = imageSelectors[tabIndex];
    var targetElement = imageSelector ? $(imageSelector) : null;


    if (targetElement) {

        var arPreviewRect = $('#imageARPreview');
        if (!arPreviewRect) {
            arPreviewRect = document.createElement('div');
            arPreviewRect.id = "imageARPreview";
            gradioApp().appendChild(arPreviewRect);
        }



        var viewportOffset = targetElement.getBoundingClientRect();

        var viewportscale = Math.min(targetElement.clientWidth / targetElement.naturalWidth, targetElement.clientHeight / targetElement.naturalHeight);

        var scaledx = targetElement.naturalWidth * viewportscale;
        var scaledy = targetElement.naturalHeight * viewportscale;

        var clientRectTop = (viewportOffset.top + window.scrollY);
        var clientRectLeft = (viewportOffset.left + window.scrollX);
        var clientRectCentreY = clientRectTop + (targetElement.clientHeight / 2);
        var clientRectCentreX = clientRectLeft + (targetElement.clientWidth / 2);

        var arscale = Math.min(scaledx / currentWidth, scaledy / currentHeight);
        var arscaledx = currentWidth * arscale;
        var arscaledy = currentHeight * arscale;

        var arRectTop = clientRectCentreY - (arscaledy / 2);
        var arRectLeft = clientRectCentreX - (arscaledx / 2);
        var arRectWidth = arscaledx;
        var arRectHeight = arscaledy;

        arPreviewRect.style.top = arRectTop + 'px';
        arPreviewRect.style.left = arRectLeft + 'px';
        arPreviewRect.style.width = arRectWidth + 'px';
        arPreviewRect.style.height = arRectHeight + 'px';

        clearTimeout(arFrameTimeout);
        arFrameTimeout = setTimeout(function() {
            arPreviewRect.style.display = 'none';
        }, 2000);

        arPreviewRect.style.display = 'block';

    }

}


onAfterUiUpdate(function() {
    var arPreviewRect = $('#imageARPreview');
    if (arPreviewRect) {
        arPreviewRect.style.display = 'none';
    }
    if (getActiveTab()?.label === "img2img") {
        let inputs = $$('#img2img_width input, #img2img_height input');
        inputs.forEach(function(e) {
            var is_width = e.parentElement.id == "img2img_width";
            var is_height = e.parentElement.id == "img2img_height";

            if (!e.classList.contains('scrollwatch')) {
                e.addEventListener('input', function(e) {
                    dimensionChange(e, is_width, is_height);
                });
                e.classList.add('scrollwatch');
            }
            if (is_width) {
                currentWidth = e.value * 1.0;
            }
            if (is_height) {
                currentHeight = e.value * 1.0;
            }
        })
    }
})
