---
"@a11ign/foresay": patch
---

A frame of another site that takes the focus (a signup offer that covers the page, a consent notice, a chat box) is now read: each Tab stop inside it is predicted, and the first is told with the frame's dialog as NVDA's focus ancestry gives it (`Sign Up via Text for Offers, frame, Sign up for texts, dialog`). Before, the page's tree held the `iframe` and nothing under it, so the stops inside the frame had no speech at all. Only the frame that holds the focus is read, once for each tree read of its page; a frame that cannot be read leaves the page's tree as it was.
