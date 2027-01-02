# A11-1241: Foresay's builds, page servers and replays do not depend on the network, a port's place or an old bundle

Made-up pages, bundles and repositories only: no network, no build and nothing under the host's `~/.local/share/a11ign`. The two-sided build and the replay of `pass-final` on the host are reported in the pull request.

Acceptance:

```bash
env -C middleware/runtime python3 -m unittest test_a11_1017_pinned_nvda
env -C middleware/bundle python3 -m unittest test_bundle
env -C middleware/agreement python3 -m unittest test_compare_replays test_bundle_store test_changed_pages
env -C middleware/agreement python3 -m unittest test_frozen_pages test_page_ports test_standing_homes
test -z "$(git ls-files | grep host-records.json)"
```
