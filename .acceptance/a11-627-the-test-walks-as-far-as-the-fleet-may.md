# A11-627: the test walks as far as the fleet may

The corpus test stopped once the focus had come round, after one lap. The fleet's probe compares what NVDA said and often walks on, so it met stops the test never did. The test now walks to the probe's cap. A project of the development loop also gets the tests as they are at each pass.

Acceptance:
```bash
cd middleware/agreement && python3 -m unittest test_dev_loop
cd ../sample-suite && npx playwright test --project=fixtures tab-walk
```
