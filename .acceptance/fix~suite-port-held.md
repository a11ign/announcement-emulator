# The sample suite's port is one that no connection is given

A run of the sample suite takes a free loopback port from 20000 to 29999, below the ranges that Linux, macOS and Windows give to a connection or server that names no port. A port that something holds is passed over, and every load of the config in one run finds the same port. `SAMPLE_SUITE_PORT` still pins one.

Two runs that draw the same port in the same moment can still meet: one in 10,000 for each pair. This is not claimed away.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/sample-suite-port.test.ts src/ci-shape.test.ts src/box-fonts.test.ts
```
