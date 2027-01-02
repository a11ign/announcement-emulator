# A11-1269: a link that was followed is said as visited in every run

Foresay asks the browser which documents a page already holds when it attaches (`Page.getFrameTree`, right after `Page.enable`), so a load it never heard of can still have its history calls and links entered. The A11-1164 live test presses its key before the load's list is taken.

Acceptance:

```bash
cd middleware/runtime && python3 -m unittest test_a11_1269_document_there_first test_a11_1164_live test_a11_1164_visited_links test_a11_1223_visited_gesture test_silent_page test_cdp
```
