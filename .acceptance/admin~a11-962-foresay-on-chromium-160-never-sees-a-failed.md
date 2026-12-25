# A11-962: a failed video's notice on Chromium 160

Chromium 160 no longer names a video or audio that cannot be played `Unable to play media.`, and the fleet's Edge (156) does. `middleware/runtime/media_notice.py` puts the name back from the tree's `disabled` mark, on the element and in the names made from contents that hold it, **except** where the tree cannot show it (the plan's known limits):

* a failed video under `aria-disabled`, or inside a control that a disabled fieldset shuts, keeps 160's name: the rule cannot tell it from a playable one;
* a failed video inside `aria-hidden` content is not in the tree;
* a name or description taken through `<label>`, `aria-labelledby`, `aria-describedby` or `axName` lacks the notice.

The other way round, a playable video under a custom element that is out of the tree and disabled by its `ElementInternals` would be taken for failed.

159's tree is converted as before. The tests read one recording of the made-up page from each build and need no NVDA source.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_962_media_notice.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py'
```
