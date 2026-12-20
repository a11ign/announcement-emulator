# A11-753: the `as_logged` docstring is a raw string, so `\s` is no invalid escape

`middleware/runtime/predict.py`: the docstring of `as_logged` names JavaScript's `\s` and is now `r"""..."""`. Its value is unchanged (Python keeps an unknown escape as backslash and letter).

Acceptance:
```bash
set -eu
python3 -W error -c "from pathlib import Path; compile(Path('middleware/runtime/predict.py').read_text(), 'middleware/runtime/predict.py', 'exec')"
python3 -W error -c "import ast; from pathlib import Path; ast.parse(Path('middleware/runtime/predict.py').read_text())"
cd middleware/runtime && python3 -W error::SyntaxWarning -m unittest test_sweep_key test_sweep_limit test_sweeper test_node_loss
```
