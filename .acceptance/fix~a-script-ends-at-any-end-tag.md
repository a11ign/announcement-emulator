# A script ends at any end tag a browser takes

`without_inline_script` looked for `</script>` with nothing but spaces before the `>`. A browser also ends a script at `</script foo>` and `</script/>`, so on such a page the pattern ran on to the next end tag and took what stood between with it. CodeQL reported it as alert 88 (`py/bad-tag-filter`).

The command needs Python only. The first test fails on the base.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_script_end.py' -v
```
