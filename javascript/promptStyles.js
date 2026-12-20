function refreshOtherStyleTabs(tabname) {
    const current = "sync_refresh_" + tabname + "_styles";

    for (const tab of ["txt2img", "img2img"]) {
        const id = "sync_refresh_" + tab + "_styles";
        if (id === current) continue;

        const button = _(id);
        if (button) button.click();
    }
}
