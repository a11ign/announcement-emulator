---
"@a11ign/foresay": patch
---

Fewer focus moves are lost, and a lost one says more.

- A focus move on an element that is removed or hidden as it takes the focus (a cookie button, a menu item, a dialog's button) is now predicted, from the last accessibility tree that held it, where a tree had been read by the time the focus moved. Its entry in `predictedSpeech` has `treeAtMs`, and `run.json` counts these as `earlierTreeFocus`. Before, it was lost, or was silently matched to another element of the same tag.
- A focus move on an element the browser leaves out of its accessibility tree, and no tree read held, is reported as lost with the browser's reasons (`reasons`), and is not guessed at by name.
- `focusEvents` in `run.json` counts each focus move once. It counted a move again at each tree it waited for.
- A config with no `use`, and a project with no `use` in such a config, is now given the browser flags. Before, its tests ran with no prediction and nothing said so.

The new behaviour needs a runtime bundle built from this change.
