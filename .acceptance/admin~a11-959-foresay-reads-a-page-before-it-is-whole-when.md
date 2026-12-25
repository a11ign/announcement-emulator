# A11-959, step 1: the browser is asked until it can answer, and a script's key is no key

A focus move is waited for while its page's tree is read, to 20 s; with no read it ends at 1.5 s as before. The page script keeps 1,024 focused elements. An untrusted `keyup` is noted as `scripted-key`.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_959_slow_browser.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_resolution_wait.py' -v
```
