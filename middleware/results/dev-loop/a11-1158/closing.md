# A11-1158: an image NVDA rendered without its link has a space

Rule: `rendered-alone` (`middleware/docs/rules.md`, which has the source lines). Counts and ports only (ADR 0047).

## The open question

The space is NVDA's. An event that names a node has NVDA render that node alone, and the named link above it is then never asked whether unlabelled graphics are of interest (`gecko_ia2.cpp:1043`, `:1404`, `:1518`, `gecko_ia2.h:33`, and the space at `:1310`). Chromium raises that event for the image of a `::before` or `::after` whenever the pseudo-element is restyled, because it makes the image anew.

A11-1093's `graphics.md` says why its capture differs "is not known". That capture pressed NVDA+F5 after the load (`browseBufferRefreshed`), which renders the whole buffer again with the links above, and so gives no space.

## The boxes

The workers that took these jobs (the released `@a11ign/screenreader-worker`) press NVDA+F5 after the load, at 5 to 20 s, under `reuseBrowser: false` too, and their records carry no `cleanStart`. So what a page is to be heard doing, it does 25 s after the load: after that key, and before the lists are read. The plan's check, `cleanStart.bufferRefreshed: false`, is replaced by this order, read from each record's `diagnostics`.

| job | pages | used for |
| --- | --- | --- |
| fj-20261230T085401Z-19cc29 | 5 | `still` |
| fj-20261230T091651Z-32f89e | `late`, `again`, `told` | `late`, `again`, `told` |
| fj-20261230T082416Z-3d00ad | 5 | nothing: restyled before the key |

Both passes of each page agree. The words are in `middleware/runtime/fixtures/a11-1158/nvda.json`.

## Generated pages against the boxes

Every entry of the links, graphics and form field lists is Foresay's, but one thing:

- The boxes' links sweep on `still` and `late` stopped at its budget one link short.

## A changed description

The first version of this change left one case: the boxes render an `<img>` given an `aria-description` again, and Foresay did not. The boxes also say the new description of all six elements `told` gives one, which Foresay dropped (A11-1055 held that a description raises no event NVDA hears). Chromium's own expected events settle it: a changed `aria-description` reaches Windows as `EVENT_OBJECT_DESCRIPTIONCHANGE`, raised for the UI Automation event `manager_win.cc` sends. `description` is now one of `read_again.RAISES_AN_EVENT`.

`compare_replays.py` over `owner-17`, without this and with it: the 20 pages A11-1055 named, 18180 among them, and 18604 say the same on both builds.

## The seven units and the kept pages

Before is the last full pass (`owner-17`, at `86bae3d9`); after is this change. `dev_loop.sh --only ... --record`, both builds.

| port | build | before | after |
| --- | --- | --- | --- |
| 18604 | 160.0.8195.19 | 187 of 194 | 194 of 194 |
| 18604 | 159.0.8154.6 | 187 of 194 | 194 of 194 |

The seven units (graphics 6, 7, 8; links 19, 29, 57, 58) are right on both. The first of the two readings had one Tab stop on 159 that one box reading alone had, differing in letter case; the second did not.

The kept pages with such images are those whose newest recordings of `owner-17` hold an image with no element and no name: 18101, 18111, 18164, 18509, 18522, 18604, 18608, 18686 and 18704. All nine were read. The other eight have the same units before and after on both builds, so no new miss. Of the 45 pages with an image with no name in a link, the rest hold an `<img>` or `<svg>`.

Six guard pages were read beside them. One, 18179, had one Tab stop out of order on 160 in one reading, with the expected and predicted words equal; read again, it was 137 of 137 on both builds. 18113 had no earlier reading to compare with on 160; its reading after is 193 of 193.
