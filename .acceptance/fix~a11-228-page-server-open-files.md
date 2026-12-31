The server of the saved pages answers a page while more connections are open than the number of open files its process started with. It asks for as many as the system allows it, 65,536 at most. A machine that allows no more than the process started with is left as it is.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_frozen_pages.Serve
```
