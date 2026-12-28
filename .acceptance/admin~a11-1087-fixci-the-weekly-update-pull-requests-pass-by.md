Closes A11-1087

The pnpm workspace has one lock file at the root and one npm entry in `.github/dependabot.yml`, so an update is one pull request with its lock file, and a test fails when a workspace is covered twice. The page server tests hold their ports until a server has them, and `serve()` in `test_standing_homes.py` fails when the server refuses a home the test did not expect.

no-release: CI settings and tests only; the published package is unchanged.

The last command runs the standing server's tests 10 times beside `held_ports.py take`, in a network of its own so that no other run on the host loses a port. The ticket's count is 100: give `seq 1 100`.

Acceptance:

```bash
pnpm --dir middleware exec rstest run src/dependabot-workspace.test.ts src/ci-shape.test.ts src/typescript-toolchain.test.ts src/playwright-chromium.test.ts
pnpm --dir middleware exec dependabot-config --check --root ..
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_held_ports.py'
bwrap --unshare-net --unshare-pid --die-with-parent --dev-bind / / sh -c 'python3 middleware/agreement/held_ports.py take > /dev/null & sleep 2; cd middleware/agreement || exit 1; for i in $(seq 1 10); do python3 -m unittest test_standing_homes || exit 1; done'
```
