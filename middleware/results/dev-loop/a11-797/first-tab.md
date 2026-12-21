# A11-797: the first Tab from NVDA's caret (`_tabOverride`)

Replay of the `a781s3r1` recordings (`replay_pass.sh --pass a781s3r1 --primary-only`) on `main` (effdd70) and on the change, each scored by `dev_loop.sh --score-only`. The replay is deterministic. Run with 3 jobs on the Owner's cap of 6 reading jobs in total for the host.

## Units

```
159.0.8154.6: before 9922 of 10083, after 9923 of 10083, gained 1
160.0.8195.19: before 9870 of 10030, after 9871 of 10030, gained 1
pages that moved (build, page: agreed/units before -> after):
  159.0.8154.6 http://capture-host:18111/: 239/240 -> 240/240  (+1)
  160.0.8195.19 http://capture-host:18111/: 239/240 -> 240/240  (+1)
pages lower: 0
```

**Gain: 1 unit on 159 (9922 to 9923 of 10083) and 1 unit on 160 (9870 to 9871 of 10030), both on page 18111. No page is lower on either build.** Both figures stay 98.4%.

NVDA's rule fits the fleet's first stop on more pages than the units show: on most pages the scorer already pairs the fleet's stop 0 with Foresay's stop 1, so what changes is which stop is told first, and the units move on a page only where that was not so.

## How it got here

Three replays of the change were made. The first overrode the Tab and told the target with no event of its own, so the target lost the `off screen` the browser's event had supplied: 18146 lost one unit on both builds and 18117 on 160. Taking the target's off-screen state from the tree in force fixed those two and cost 18167 on 159 (the page scrolls to a node NVDA focuses, and the fleet says it is on the screen). The third judges the target as any focus move is judged (`stays_off_screen`) and waits for the browser's scroll as a focus move does: no page is lower.

## The seven P2 pages, first stop

- 18111 (banner with tabindex -1), 159: before miss `Skip to main content, link, focused, linked, same page`; after agree `banner landmark, focused`; fleet `banner landmark, focused`
- 18111 (banner with tabindex -1), 160: before miss `Skip to main content, link, focused, linked, same page`; after agree `banner landmark, focused`; fleet `banner landmark, focused`
- 18117 (skip link, off screen), 159: before miss `Skip to main content, link, focused, linked, same page`; after miss `Home, link, focused, linked, same page`; fleet `Home, link, focused, linked, off screen, same page`
- 18117 (skip link, off screen), 160: before agree `Home, link, focused, linked, off screen, same page`; after agree `Home, link, focused, linked, off screen, same page`; fleet `Home, link, focused, linked, off screen, same page`
- 18122 (skip link, visited), 159: before miss `Skip to content, link, focused, linked, same page`; after miss `Netlify, link, focused, linked, same page`; fleet `Netlify, link, focused, visited, linked, same page`
- 18122 (skip link, visited), 160: before miss `Skip to content, link, focused, linked, same page`; after miss `Netlify, link, focused, linked, same page`; fleet `Netlify, link, focused, visited, linked, same page`
- 18142 (focusable cookie paragraph), 159: before miss `None`; after miss `paragraph, focused`; fleet `We use cookies to enable you to make purchases, to enhance your shopping experience and to provide our services. We also use cookies to understand how customers use our services (for example, by measuring site visits) so we can make improvements. If you agree, we'll also use third-party cookies to show relevant content in ads and measure ad performance. Choose Decline to reject, or Customise to learn more. You can change your choices at any time by visiting Cookie Preferences dot To learn more about how cookies are used, please visit our Cookie Notice dot To learn more about how Abe Books uses your personal information, please visit our Privacy Notice., paragraph, focused`
- 18142 (focusable cookie paragraph), 160: before miss `None`; after miss `paragraph, focused`; fleet `We use cookies to enable you to make purchases, to enhance your shopping experience and to provide our services. We also use cookies to understand how customers use our services (for example, by measuring site visits) so we can make improvements. If you agree, we'll also use third-party cookies to show relevant content in ads and measure ad performance. Choose Decline to reject, or Customise to learn more. You can change your choices at any time by visiting Cookie Preferences dot To learn more about how cookies are used, please visit our Cookie Notice dot To learn more about how Abe Books uses your personal information, please visit our Privacy Notice., paragraph, focused`
- 18144 (skip link), 159: before miss `SKIP TO MAIN CONTENT, link, focused, linked, off screen, same page`; after miss `SKIP TO NEWS NAVIGATION, SETTINGS AND SEARCH, link, focused, linked, off screen, same page`; fleet `SKIP TO NEWS NAVIGATION, SETTINGS AND SEARCH, link, focused, linked, same page`
- 18144 (skip link), 160: before miss `SKIP TO MAIN CONTENT, link, focused, linked, off screen, same page`; after miss `SKIP TO NEWS NAVIGATION, SETTINGS AND SEARCH, link, focused, linked, off screen, same page`; fleet `SKIP TO NEWS NAVIGATION, SETTINGS AND SEARCH, link, focused, linked, same page`
- 18145 (skip link, off screen), 159: before miss `Skip to main Navigation, link, focused, linked, off screen, same page`; after miss `Skip to main Navigation, link, focused, linked, off screen, same page`; fleet `Skip to main Navigation, link, focused, linked, off screen, same page`
- 18145 (skip link, off screen), 160: before miss `Skip to main Navigation, link, focused, linked, off screen, same page`; after miss `Skip to main Navigation, link, focused, linked, off screen, same page`; fleet `Skip to main Navigation, link, focused, linked, off screen, same page`
- 18515 (page takes focus on load), 159: before miss `Privacy Policy, link, focused, linked`; after miss `Privacy Policy, link, focused, linked`; fleet `Previous Slide, button, focused`
- 18515 (page takes focus on load), 160: before miss `Privacy Policy, link, focused, linked`; after miss `Privacy Policy, link, focused, linked`; fleet `Previous Slide, button, focused`

## Still missing

- 18117 (159 only), 18144: the stop is now the fleet's, and the words differ in `off screen`: 18117 on 159 lacks it where the fleet has it, and 18144 says it where the fleet does not (the fleet's page scrolled to the skip link NVDA focused). 18117 on 160 agrees.
- 18145: the stop and its words equal the fleet's and the unit still misses on a later channel of the same stop; not looked at here.
- 18142: the paragraph is told, with no name (Chromium names it from its content only while it has the focus, and the browser never focuses it).
- 18122: `visited` is the fleet's browsing history.
- 18515: the page takes the focus on load, so NVDA passes the Tab on; the fleet's walk presses Control+Home first.
