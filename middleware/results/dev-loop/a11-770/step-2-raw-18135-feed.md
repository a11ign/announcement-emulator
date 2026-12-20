# A11-770: 18135's feed items read raw (the largest page, 75 units over the four reading-builds)

Counts, ports and kinds only (ADR 0047). Rows: `out-a765-5a/units/units.jsonl`, build 160, port 18135; the fleet's records `capture-host-18135-search-ebd40d07.f1/.f2`; the served snapshot's script.

## What the raw records show

* 11 stops of the feed's articles (`Tab`) per reading-build. The fleet's two passes agree with each other on every one (`fleet_text_1` == `fleet_text_2`). Fleet: `<name>, document, focused, read only, N of 30, ￼`. Foresay: `<name>, article, focused, read only, N of 20`. Three things differ in each unit: the role word, the set size, and the trailing embedded-object character.
* The page's script renders each result as `<article aria-labelledby aria-setsize="-1" aria-posinset=r+1 tabindex=0>`, so the set size on both sides is the browser's own count of the feed's articles, not an authored number. Foresay counts 20 articles; the fleet's count is 30: the page had loaded 30 results when the fleet read it and 20 when Foresay did (the search page loads further result pages as it is used). That is not a rule of the stand-in.
* Across all four reading-builds' rows, the fleet never says `article` as a role of a focused node on any page (18174's `article` is a word in a URL). The fleet says `document, focused, read only` for a focused article, and adds the embedded-object character where the node's text is made of child objects. Foresay's stand-in reports `xml-roles: article` for the role (`emu/standin.py:19`, reconstructed, not read from Chromium). One page is the whole evidence for the role word; the exam-4 and dev sets hold no second focused article.
* 3 more units on this page are `off screen` that Foresay adds (a footer button and two links at tops 1047-1229 against a viewport of 1041): see `pages.md`. 5 are check boxes whose label is truncated at a different length: not read raw in this note.

## Why no code is written for it

A change of the role word (and the trailing character) would still leave `N of 30` against `N of 20` in each of the 11 units, so none of them would turn to agree: the fix would not move the figure, and the keep rule needs it to rise on a build. The set size is where the two sides' pages differ (how many results had loaded), which is page timing: the fleet side loaded one more page of results, or Foresay's walk did not load it. Which of the two is not decided by the rows. A replay cannot show it either: it replays recorded trees, and Foresay's recorded tree holds 20 articles.

## What would decide it (next step, not done here)

Read Foresay's own recording of 18135 for what loads the third page of results (a scroll, an observer, a timer) and whether Foresay's walk triggers it (the fleet's walk scrolled to the footer first). If Foresay's page would load 30 under the same walk, that is a Foresay-side rule (scroll or observer timing, in `middleware/runtime/` and `q3/livepage.py`), and the role/embedded-character fix can then be measured with it. Until then the 11 units stay named page state in the fleet request.
