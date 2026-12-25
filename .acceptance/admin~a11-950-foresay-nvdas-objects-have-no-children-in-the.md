# A11-950: NVDA's objects have their children everywhere

An NVDAObject now has its children everywhere, and a tab panel or ARIA dialog gets the `xml-roles` that take NVDA's `Dialog` class from it. The object tests need NVDA 2026.3.2 in `$EMU_DOWNLOADS` and are skipped without it. The replay of the eight kept recordings is in `middleware/results/dev-loop/a11-950/closing.md`.

Acceptance:
```bash
export EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/.local/share/a11ign/dev-loop/cache/160.0.8195.19/0.0.0-linux-x64}"
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_950_children.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_891_alerts.py' -v
```
