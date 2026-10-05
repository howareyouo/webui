// Monitors the gallery and sends a browser notification when the leading image is new.

let lastHeadImg = null;
let notificationButton = null;

onAfterUiUpdate(function() {
    if (notificationButton == null) {
        notificationButton = _('request_notifications')

        if (notificationButton != null) {
            notificationButton.addEventListener('click', () => {
                void Notification.requestPermission()
            }, true)
        }
    }

    const galleryPreviews = $$('#txt2img_results .thumbnail-item > img, #img2img_results .thumbnail-item > img')

    if (galleryPreviews.length == 0) return

    const headImg = galleryPreviews[0].src

    if (headImg == null || headImg == lastHeadImg) return

    lastHeadImg = headImg

    // play notification sound if available
    const notificationAudio = $('#audio_notification audio');
    if (notificationAudio) {
        notificationAudio.volume = opts.notification_volume / 100.0 || 1.0
        notificationAudio.play()
    }

    if (document.hasFocus()) return
    if (typeof Notification === 'undefined' || Notification.permission !== 'granted') return

    // Multiple copies of the images are in the DOM when one is selected. Dedup with a Set to get the real number generated.
    const imgs = new Set(galleryPreviews.map(img => img.src));

    const notification = new Notification('Stable Diffusion', {
        body: `Generated ${imgs.size > 1 ? imgs.size - opts.return_grid : 1} image${imgs.size > 1 ? 's' : ''}`,
        icon: headImg,
        image: headImg,
    })

    notification.onclick = function() {
        parent.focus()
        this.close()
    }

    // Remove the focus listener once the notification is gone, so repeated
    // generations don't accumulate listeners on window.
    const closeOnFocus = () => notification.close()
    window.on('focus', closeOnFocus, {once: true})
    notification.onclose = () => window.removeEventListener('focus', closeOnFocus)

    setTimeout(() => notification.close(), 9999)
});
