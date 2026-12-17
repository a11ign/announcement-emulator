---
"@a11ign/foresay": patch
---

A tree read after a menu has closed no longer stops the runtime when the stop that has the focus was one of the menu's links: the state change of the focus chain skips a node the new read no longer holds.
