# Deepen the javascript/ layer behind modules, keeping global aliases for extensions

The browser front-end is ~22 classic `<script>` files sharing one global scope, so cross-cutting concepts (Prompt editing, Options, Popup, Task submission, Tab element ids, Gallery selection) are smeared across many files. We are consolidating each into a module with a small interface. We deliberately keep thin global function aliases (e.g. `popup`, `closePopup`, `popupId`, `updateInput`, `selected_gallery_index`, `get_tab_index`, `startTask`, `cardClicked`) and keep `opts` as a live global, because third-party extensions and Python `_js=` callbacks call these by name and are outside our control. Internal code should reach the module interface; the aliases are a compatibility facade, not the intended seam.

## Consequences

- A future reader will see both a clean module and a global alias with the same behaviour. That duplication is intentional and should not be "cleaned up" by deleting the alias — removing it breaks extensions we cannot see.
- New behaviour goes into the module. The alias only ever forwards to it.
