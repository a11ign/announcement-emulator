---
'@a11ign/foresay': patch
---

`foresay open <address>` opens a page in a browser of its own, with no test runner, and prints the speech predicted for it until the browser is closed or Ctrl+C. `--jsonl` writes the session's events instead. `foresay.launch` with no browser named now finds the installed one, as `foresay doctor` does.
