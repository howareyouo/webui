// Task module: owns the "start a Task" ritual — mint an id, wire progress
// polling, toggle submit buttons, persist the id when restorable, and place
// the id into the positional args the Python side expects. The global
// startTask / create_submit_args names remain as compatibility aliases.

var task = (function () {
    // Copy the incoming args and null the trailing gallery slot (gradio sends
    // the previous outputs back with each submit; dropping the gallery avoids
    // an unnecessary upload round-trip).
    function createSubmitArgs(rawArgs) {
        const res = Array.from(rawArgs)
        if (Array.isArray(res[res.length - 3])) {
            res[res.length - 3] = null
        }
        return res
    }

    // Start a Task for a tab: toggle buttons, poll progress, persist the id.
    function startTask(tabname, restoreProgress) {
        showSubmitButtons(tabname, false)

        const id = randomId()

        if (restoreProgress) {
            localSet(tabname + '_task_id', id)
        }

        requestProgress(id, _(uiIds.tab(tabname).gallery_container), _(uiIds.tab(tabname).gallery), function () {
            showSubmitButtons(tabname, true)
            if (restoreProgress) {
                localRemove(tabname + '_task_id')
                showRestoreProgressButton(tabname, false)
            }
        })

        return id
    }

    // Start a Task against an arbitrary container/gallery and return its id.
    function begin(spec) {
        const id = randomId()
        requestProgress(
            id,
            spec.container,
            spec.gallery || null,
            spec.atEnd || function () {},
            spec.onProgress,
            spec.inactivityTimeout
        )
        return id
    }

    // Start a Task and return the submit args with the id at position 0.
    function run(spec, rawArgs) {
        const id = begin(spec)
        const res = createSubmitArgs(rawArgs)
        res[0] = id
        return res
    }

    return {createSubmitArgs, startTask, begin, run}
})()

function create_submit_args(args) {
    return task.createSubmitArgs(args)
}
function startTask(tabname, restoreProgress) {
    return task.startTask(tabname, restoreProgress)
}
