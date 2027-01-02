# A scroll that only moved the page sends the walk of the lists nothing (A11-1256)

With `scrollAsNvda`, a tree read after a scroll is sent to the sweeper only when a list could say something new of it, and NVDA's buffer is made again only then. The block needs no browser and no NVDA.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1256_places.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1127_scrolls.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1155_held_reads.py'
```
