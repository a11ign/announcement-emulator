---
"@a11ign/foresay": patch
---

A focus move that was not told now says how the runtime's question to the browser ended (`node`, `ignored`, `timeout`, `no-element`, `failed`, `closed`) and which element it was. Before, `no-node` covered a move the browser named a DOM node for that no tree held, and a move the browser never answered, and a report could not tell them apart or name the element. The `lost` records, the test's JSON (`byResolution`, `elements`) and its text carry them, and the `no-node` reason no longer claims the element was missing from the tree only.
