# A mirrored frame's root path is answered with the file the saved page holds, where the page is switched on

A frame saved from another host asks for its files by a root path, and the saved-pages server answered 404 although it held them. The rule that answers them is behind a per-page switch, `mirrored_root_paths`, which no page has yet, so nothing that is served changes.

The tests use a made-up page. The equal `served` hashes of the 246 saved pages, and the list of pages the rule would change (`middleware/results/dev-loop/a11-963/`), need the saved pages, which stay on the agents host (ADR 0047).

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_ports.py'
```
