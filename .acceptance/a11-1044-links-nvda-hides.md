# A11-1044: what NVDA hides as presentation is hidden

A node that takes the focus and whose role attribute has the word `presentation` is hidden, as `GeckoVBufBackend_t::fillVBuf` hides it (`gecko_ia2.cpp:709-712`). The readings of the ticket's pages are in `middleware/results/dev-loop/a11-1044/closing.md`; they need the agents host and are not run here.

The first block runs the rule's tests on made-up trees. The two that boot NVDA skip without NVDA's source. The second holds that the trees of the recorded pages are read as before.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1044_hidden_by_role.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py' -v
```
