# A11-1113: the test reaches a control as the boxes do

A field is focused and never clicked, the first Tab after `Control+Home` is kept from the page, a capture listener on `window` included, and the first stop is not left selected. Foresay takes a noted selection where the value is unchanged, and tells only where a focus that a handler passed on comes to rest.

The port readings and the fleet capture need the fleet and the agents host and are not part of the block. `AsTheBoxes` skips where NVDA's source is not there.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1113_as_the_boxes.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1054_one_stop_a_tab.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1084_corpus_start.py'
```
