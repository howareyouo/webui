
function start_training_textual_inversion() {
    $('#ti_error').innerHTML = '';

    var id = task.begin({
        container: _('ti_output'),
        gallery: _('ti_gallery'),
        onProgress: function(progress) {
            _('ti_progress').innerHTML = progress.textinfo;
        }
    });

    var res = Array.from(arguments);

    res[0] = id;

    return res;
}
