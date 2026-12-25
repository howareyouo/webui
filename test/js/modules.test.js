'use strict'

const test = require('node:test')
const assert = require('node:assert')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')

const jsDir = path.join(__dirname, '..', '..', 'javascript')

function makeSandbox() {
    const noop = () => {}
    const sandbox = {
        onUiUpdate: noop,
        onAfterUiUpdate: noop,
        onUiLoaded: noop,
        onOptionsChanged: noop,
        onOptionsAvailable: noop,
        onUiTabChange: noop,
        executeCallbacks: noop,
        optionsAvailableCallbacks: [],
        optionsChangedCallbacks: [],
        $: () => null,
        $$: () => [],
        _: () => null,
        createElement: () => ({ replaceChildren: noop }),
        updateInput: noop,
        randomId: () => 'id',
        localSet: noop,
        localGet: () => null,
        localRemove: noop,
        requestProgress: noop,
        showSubmitButtons: noop,
        showRestoreProgressButton: noop,
        getActiveTabContent: () => null,
        gradioApp: () => ({ querySelectorAll: () => [] }),
        document: {
            addEventListener: noop,
            querySelector: () => null,
            querySelectorAll: () => [],
            getElementById: () => null,
            body: {},
        },
    }
    sandbox.window = sandbox
    return sandbox
}

const files = [
    'uiIds.js',
    'promptTextarea.js',
    'options.js',
    'popup.js',
    'task.js',
    'gallery.js',
    'uiTab.js',
]

function loadAll() {
    const sandbox = makeSandbox()
    const ctx = vm.createContext(sandbox)
    for (const f of files) {
        const code = fs.readFileSync(path.join(jsDir, f), 'utf8')
        vm.runInContext(code, ctx, { filename: f })
    }
    return sandbox
}

const s = loadAll()

test('uiIds.tab resolves generation-tab element ids from the shared table', () => {
    assert.strictEqual(s.uiIds.tab('txt2img').gallery, 'txt2img_gallery')
    assert.strictEqual(s.uiIds.tab('txt2img').generate, 'txt2img_generate')
    assert.strictEqual(s.uiIds.tab('img2img').save, 'save_img2img')
    assert.strictEqual(s.uiIds.tab('img2img').img2img_mode, 'mode_img2img')
    assert.strictEqual(s.uiIds.tab('img2img').update_resize_to, 'img2img_update_resize_to')
    assert.strictEqual(s.uiIds.tab('txt2img').neg_prompt, 'txt2img_neg_prompt')
})

test('promptTextarea.format collapses whitespace and separators', () => {
    assert.strictEqual(s.promptTextarea.format('  one ,  two  '), 'one, two')
})

test('promptTextarea.removeTag removes a matching extra-network tag', () => {
    const res = s.promptTextarea.removeTag('a, <lora:test:1>, b', '<lora:test:1>', false, ', ')
    assert.strictEqual(res.replaced, true)
    assert.ok(!res.value.includes('<lora:test:1>'))
    assert.strictEqual(res.value, 'a, b')
})

test('promptTextarea.append honours the separator', () => {
    assert.strictEqual(s.promptTextarea.append('x', 'y', ','), 'x, y')
})

test('promptTextarea exposes compatibility globals', () => {
    assert.strictEqual(typeof s.formatPrompt, 'function')
    assert.strictEqual(typeof s.updatePromptArea, 'function')
    assert.strictEqual(typeof s.tryToRemoveExtraNetworkFromPrompt, 'function')
    assert.strictEqual(typeof s.registerPrompt, 'function')
    assert.strictEqual(typeof s.activePromptTextarea, 'object')
})

test('task.createSubmitArgs nulls the trailing gallery slot', () => {
    const res = s.task.createSubmitArgs(['a', 'b', 'c', ['x'], 'e', 'f'])
    assert.strictEqual(res.length, 6)
    assert.strictEqual(res[3], null)
    assert.strictEqual(res[0], 'a')
    assert.strictEqual(res[1], 'b')
    assert.strictEqual(res[2], 'c')
    assert.strictEqual(typeof s.create_submit_args, 'function')
    assert.strictEqual(typeof s.startTask, 'function')
})

test('gallery.pickIndex resolves the effective index', () => {
    assert.strictEqual(s.gallery.pickIndex(0, 5), -1)
    assert.strictEqual(s.gallery.pickIndex(1, -1), 0)
    assert.strictEqual(s.gallery.pickIndex(3, 5), 0)
    assert.strictEqual(s.gallery.pickIndex(3, 1), 1)
    assert.strictEqual(s.gallery.pickIndex(3, 2), 2)
})

test('gallery exposes compatibility globals', () => {
    assert.strictEqual(typeof s.all_gallery_buttons, 'function')
    assert.strictEqual(typeof s.selected_gallery_index, 'function')
    assert.strictEqual(typeof s.extract_image_from_gallery, 'function')
})

test('extract_image_from_gallery returns the gallery argument list', () => {
    const img = { image: { path: '/tmp/a.png' }, caption: null }
    const single = s.extract_image_from_gallery([img])
    assert.strictEqual(Array.isArray(single), true)
    assert.strictEqual(single.length, 1)
    assert.strictEqual(single[0].length, 1)
    assert.strictEqual(single[0][0].image.path, '/tmp/a.png')
    const empty = s.extract_image_from_gallery([])
    assert.strictEqual(empty.length, 1)
    assert.strictEqual(empty[0], null)
})

test('uiTab.tabElemId builds element ids from a tab object', () => {
    assert.strictEqual(s.tabElemId({ id: 'tab_img2img' }, 'prompt'), 'img2img_prompt')
    assert.strictEqual(s.tabElemId({ id: 'tab_txt2img' }, 'seed'), 'txt2img_seed')
    assert.strictEqual(s.tabElemId(null, 'x'), null)
})

test('uiTab.get_tab_index is a compatibility alias', () => {
    assert.strictEqual(typeof s.getTabIndex, 'function')
    assert.strictEqual(typeof s.get_tab_index, 'function')
})

test('options.parse handles valid and invalid JSON', () => {
    assert.strictEqual(s.options.parse('{"a":1}').a, 1)
    assert.strictEqual(s.options.parse('bad'), null)
})

test('popup module exposes its interface and aliases', () => {
    assert.strictEqual(typeof s.popupManager.open, 'function')
    assert.strictEqual(typeof s.popupManager.openById, 'function')
    assert.strictEqual(typeof s.popupManager.close, 'function')
    assert.strictEqual(typeof s.popup, 'function')
    assert.strictEqual(typeof s.closePopup, 'function')
    assert.strictEqual(typeof s.popupId, 'function')
})
