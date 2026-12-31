# A refused frame holds what Edge's error page says in a frame of its size (A11-1157)

`middleware/runtime/refused_frame.py` gives the empty error page of a refused frame the block Edge has there, with the words `Microsoft Edge` where a box heard them at that size. The sizes are measured on Edge 156, not read from a source: Edge's page is not public. A frame whose size the browser does not tell keeps its empty document.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_refused_frame test_a11_934_words
```
