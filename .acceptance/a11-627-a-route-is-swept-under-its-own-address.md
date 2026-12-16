# A11-640: a state is keyed by its own address

Two routes with the same tree are two states, and each is swept once.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_sweep_key test_sweep_limit test_sweeper test_node_loss
```
