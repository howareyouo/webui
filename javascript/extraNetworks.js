function setupExtraNetworksForTab(tabname) {
    let tabnav = $(`#${uiIds.tab(tabname).extra_tabs} > .tab-nav`)

    $$(`#${uiIds.tab(tabname).extra_tabs} .extra-page`).forEach(function (page) {
        let search = $(`#${page.id}_search`)
        let sort_mod = $(`#${page.id}_sort`)
        let sort_dir = $(`#${page.id}_sort_dir`)

        let applyFilter = function (sort) {
            let searchTerm = search.value.toLowerCase()
            let parent = $('.extra-network-cards', page)
            for (let card of parent.children) {
                // A card's searchable text is static, so compute it once and cache
                // it on the element (cards are replaced wholesale when refreshed).
                if (card.dataset.searchText === undefined) {
                    card.dataset.searchText = $$('.search_terms', card).map(t => t.textContent).join(' ').toLowerCase()
                }
                let searchOnly = card.querySelector('.search_only')
                let visible = card.dataset.searchText.includes(searchTerm)
                if (searchOnly && searchTerm.length < 4) {
                    visible = false
                }
                card.hidden = visible ? '' : 1
            }
            localSet(search.id, search.value)
            sort == 1 && applySort()
        }

        let applySort = function () {
            let reverse = sort_dir.dataset.sortdir == 'Descending'
            let sortKey = "sort" + sort_mod.value
            let parent = $('.extra-network-cards', page)
            let sorted = Array.from(parent.children)
            sorted.sort(function (cardA, cardB) {
                let a = cardA.dataset[sortKey]
                let b = cardB.dataset[sortKey]
                let res = isNaN(a) || isNaN(b) ? a.localeCompare(b) : a - b
                return reverse ? -res : res
            })
            let frag = document.createDocumentFragment()
            sorted.forEach(el => frag.appendChild(el))
            parent.replaceChildren(frag)
            localSet(sort_mod.id, sort_mod.value)
            localSet(sort_dir.id, sort_dir.dataset.sortdir)
        }

        search.value = localGet(search.id, '')
        sort_mod.value = localGet(sort_mod.id, 'Default')
        sort_dir.dataset.sortdir = localGet(sort_dir.id, 'Ascending')

        search.on("input", debounce(applyFilter, 500))
        extraNetworksApplyFilter[page.id] = applyFilter
        extraNetworksApplySort[page.id] = applySort

        tabnav.lastElementChild.before($('.extra-network-control', page))

        if (page.style.display != "none") {
            extraNetworksShowControlsForPage(tabname, page.id)
        }
    })

    let tabIds = uiIds.tab(tabname)
    promptTextarea.register(tabname, tabIds.prompt)
    promptTextarea.register(tabname, tabIds.neg_prompt)
}

function extraNetworksMovePromptToTab(tabname, id, showPrompt, showNegativePrompt) {
    if (!$('.toprow-compact-tools')) return; // only applicable for compact prompt layout

    let promptContainer = _(uiIds.tab(tabname).prompt_container)
    let prompt = _(uiIds.tab(tabname).prompt_row)
    let negPrompt = _(tabname + '_neg_prompt_row')
    let elem = id ? _(id) : null

    if (showNegativePrompt && elem) {
        elem.prepend(negPrompt)
    } else {
        promptContainer.prepend(negPrompt)
    }

    if (showPrompt && elem) {
        elem.prepend(prompt)
    } else {
        promptContainer.prepend(prompt)
    }

    if (elem) {
        elem.classList.toggle('extra-page-prompts-active', showNegativePrompt || showPrompt);
    }
}


function extraNetworksShowControlsForPage(tabname, tabname_full) {
    $$(`#${uiIds.tab(tabname).extra_tabs} > .tab-nav .extra-network-control`).forEach(function (el) {
        el.hidden = el.role != tabname_full
    })
}


function extraNetworksUnrelatedTabSelected(tabname) { // called from python when user selects an unrelated tab (generate)
    extraNetworksMovePromptToTab(tabname, '', false, false);
    extraNetworksShowControlsForPage(tabname, null);
}

function extraNetworksTabSelected(tabname, id, showPrompt, showNegativePrompt, tabname_full) { // called from python when user selects an extra networks tab
    extraNetworksMovePromptToTab(tabname, id, showPrompt, showNegativePrompt);
    extraNetworksShowControlsForPage(tabname, tabname_full);
    applyExtraNetworkFilter(tabname_full, 1)
}

function applyExtraNetworkFilter(tabname_full, sort, subdir) {
    if (subdir != undefined) {
        $(`#${tabname_full}_search`).value = subdir
    }
    setTimeout(() => extraNetworksApplyFilter[tabname_full](sort), 1)
}

function applyExtraNetworkSort(tabname_full) {
    setTimeout(() => extraNetworksApplySort[tabname_full](), 1)
}

let extraNetworksApplyFilter = {};
let extraNetworksApplySort = {};

function cardClicked(tabname, textToAdd, textToAddNegative, allowNegativePrompt) {
    let textarea = allowNegativePrompt ? promptTextarea.active(tabname) : $(`#${uiIds.tab(tabname).prompt} textarea`)
    if (textarea.start != textarea.end) {
        promptTextarea.replaceSelection(textarea, textToAdd)
    } else if (textToAddNegative) {
        promptTextarea.insert(textToAdd, textarea)
        promptTextarea.insert(textToAddNegative, $(`#${uiIds.tab(tabname).neg_prompt} textarea`), true)
    } else {
        promptTextarea.insert(textToAdd, textarea)
    }
}

function saveCardPreview(evt, tabname, filename) {
    let textarea = $('#' + tabname + '_preview_filename textarea')
    updateInput(textarea, filename)

    _(tabname + '_save_preview').click()
    evt.stopPropagation()
}

function extraNetworksControlSortDirClick(event, tabname, extra_networks_tabname) {
    let el = event.currentTarget
    el.dataset.sortdir = el.dataset.sortdir == "Ascending" ? "Descending" : "Ascending"
    applyExtraNetworkSort(tabname + "_" + extra_networks_tabname)
}

function extraNetworksFlattenMetadata(obj) {
    const result = {};

    // Convert any stringified JSON objects to actual objects
    for (const key of Object.keys(obj)) {
        if (typeof obj[key] === 'string') {
            try {
                const parsed = JSON.parse(obj[key]);
                if (parsed && typeof parsed === 'object') {
                    obj[key] = parsed;
                }
            } catch (error) {
                continue;
            }
        }
    }

    // Flatten the object
    for (const key of Object.keys(obj)) {
        if (typeof obj[key] === 'object' && obj[key] !== null) {
            const nested = extraNetworksFlattenMetadata(obj[key]);
            for (const nestedKey of Object.keys(nested)) {
                result[`${key}/${nestedKey}`] = nested[nestedKey];
            }
        } else {
            result[key] = obj[key];
        }
    }

    // Special case for handling modelspec keys
    for (const key of Object.keys(result)) {
        if (key.startsWith("modelspec.")) {
            result[key.replaceAll(".", "/")] = result[key];
            delete result[key];
        }
    }

    // Add empty keys to designate hierarchy
    for (const key of Object.keys(result)) {
        const parts = key.split("/");
        for (let i = 1; i < parts.length; i++) {
            const parent = parts.slice(0, i).join("/");
            if (!result[parent]) {
                result[parent] = "";
            }
        }
    }

    return result;
}

function extraNetworksShowMetadata(text) {
    try {
        let parsed = JSON.parse(text);
        if (parsed && typeof parsed === 'object') {
            parsed = extraNetworksFlattenMetadata(parsed);
            const table = createVisualizationTable(parsed, 0);
            popup(table);
            return;
        }
    } catch (error) {
        console.error(error);
    }

    popup(createElement('pre', 'popup-metadata', { textContent: text }))
}

function extraNetworksCardName(event) {
    return event.target.parentElement.parentElement.dataset.name
}

function extraNetworksRequestMetadata(event, page) {
    let showError = function () {
        extraNetworksShowMetadata('there was an error getting metadata')
    }
    let item = extraNetworksCardName(event)
    requestGet("./sd_extra_networks/metadata", { page, item }, function (data) {
        if (data && data.metadata) {
            extraNetworksShowMetadata(data.metadata)
        } else {
            showError()
        }
    }, showError)

    event.stopPropagation()
}

let extraPageUserMetadataEditors = {}

function extraNetworksEditUserMetadata(event, tabname, extraPage) {
    let id = tabname + '_' + extraPage + '_edit_user_metadata'

    let editor = extraPageUserMetadataEditors[id]
    if (!editor) {
        editor = {
            page: _(id),
            nameTextarea: $("#" + id + "_name textarea"),
            button: $("#" + id + "_button")
        }
        extraPageUserMetadataEditors[id] = editor
    }
    updateInput(editor.nameTextarea, extraNetworksCardName(event))
    editor.button.click()

    popup(editor.page)
    event.stopPropagation()
}

function extraNetworksRefreshSingleCard(page, tabname, name, extra_networks_tabname = page.replace(' ', '_')) {
    requestGet("./sd_extra_networks/get-single-card", { page, tabname, name }, function (data) {
        if (data?.html) {
            let card = $(`#${tabname}_${extra_networks_tabname}_html .card[data-name="${name}"]`)
            card.replaceWith(createElementFromHtml(data.html))
        }
    })
}

function txt2imgLoaded() {
    setupExtraNetworksForTab('txt2img')
}

function img2imgLoaded() {
    setupExtraNetworksForTab('img2img')
}
