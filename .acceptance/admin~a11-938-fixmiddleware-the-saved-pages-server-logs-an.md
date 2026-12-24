# A11-938: the saved-pages server ends a request quietly when the browser has hung up

`frozen_pages.py serve` no longer prints "Exception occurred during processing of request" for a `ConnectionResetError` or a `BrokenPipeError`. Every other exception is logged as before.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py' -v
```
