# Foresay keeps every empty piece of NVDA's speech, as the fleet's record does (A11-1195)

`predictor/nvda.py` `phrase` keeps every string of a speech sequence (rules.md `empty-piece`), so the words of focus moves, page loads and NVDA+Tab gain the commas NVDA's record has. The placeholder exception is gone.

The block below runs the pure tests of `phrase`, of the history match and of the history's spoken words, which need neither NVDA nor a browser. The made pages and the boxes' lines in the same test file need NVDA and a browser, and skip without them. The replay and the compute-server reading are in `middleware/results/dev-loop/a11-1195/`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1195_empty_pieces.py' -k ThePhrase
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_pure.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_934_words.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1137_history.py' -k TheWordsSpoken
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_why.py' -k TheEmptyPieces
```
