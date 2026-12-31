# A full pass reads both browser versions from one queue

A free copy takes the next page of either version, so that no place stands empty behind one slow page. Each version keeps its own readings folder, report, failures and spoilt-reading rules, and a page is read by the browser of its own version.

Acceptance:
```bash
cd middleware/agreement && python3 -m unittest test_a11_1194_one_queue test_page_queue test_page_times -v
```

No page is read by a real browser: the corpus run is a stand-in.
