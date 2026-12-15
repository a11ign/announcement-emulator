# Round <n> of the agreement: the rule, fixed before the first fleet capture of <ticket>

This is the part of a round's `rule.md` that every round states the same way, so a new round starts from it and keeps the two sections below. Copy the previous round's `rule.md` for the rest (what is adopted unchanged,
what changes, the bars, the figures), and fill in what is in angle brackets.

## The pages

* `candidates.json` is committed **before any candidate is opened** by a browser, the emulator or the fleet: <n> addresses in each of five categories (`gov`, `education`, `commerce`, `news`, `app-like`), no two on
  one host, each with why it was nominated.
* `agreement/select_round_pages.py --round results/agreement-round-<n> --quota <q> --most <m> --resolved <resolved.json> --box <box>` drops a candidate whose host is one the emulator was fitted or fixed on, and
  then puts the rest in the order of the SHA-256 of their address, opens them and takes the pages, by the rule in its docstring.

### Final addresses

**A listed page is listed under the address its browser ends on.** The fleet refuses a capture when the browser shows another address than the one it was asked for (`the browser is showing <x>, not the page requested`), and
a capture of a page that redirects away fails every time (round 4, A11-624: six pages, `www.` to the apex and geo redirects, on both passes and again on the retake).

* **Every candidate is resolved from a fleet box before its DOM is read**, so that a redirect made for the fleet's region shows (`--resolved`, made as the script's docstring says: one `ansible.windows.win_uri` request per
  address, through Ansible, from one ready box). Resolving from the agents host is for a quick look only: it does not see every geo redirect.
* **It is listed under its final address** when that is the same page on the same site: the host is the same (its `www.` aside), and the path is the same by the fleet's own rule (`samePath`: a trailing `/`, a `.html`
  suffix and a trailing `/index` do not count). The sample's `url` and `address` are the final address and `candidate` is the one nominated. The order of the rule is the nominated address's, as committed.
* **It is dropped** when the final address is on another host (`redirects to <final>: another host`), on another page of its host (`another page of its site`: where region and store routing shows), or on a host the
  emulator was fitted or fixed on. A candidate that cannot be resolved is dropped as `not resolved`.
* `held-out-pages.json` counts them in `redirects` (`kept` under another final address, `dropped` for a redirect), names `resolvedFrom`, and lists each drop in `rejected` with its final address. `candidates.json`
  is not written to after it is committed.

## A capture that fails for a URL mismatch is not retried

A capture that fails because the browser shows another address than the one requested (`not the page requested`) **fails the same way every time. It is not retaken.** It leaves the figure like any capture that failed,
and the write-up says how many pages left it for a URL mismatch, with the address the browser showed for each, and names them as candidates the selection should have dropped. A retake is for a capture that failed for a
reason that may not come again (a timeout, a box that went away), and the write-up says which.
