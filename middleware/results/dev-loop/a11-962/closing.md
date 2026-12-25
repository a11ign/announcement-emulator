# A11-962: a failed video's notice on Chromium 160

Counts, ports and causes only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they are never evidence.

## Cause

None of the ticket's three. The video fails in both builds, at the same time and in the same state. Chromium 160 no longer has the notice: up to 159 `AccessibilityMediaElement::TextAlternative` named a video or audio that cannot be played `Unable to play media.`, and 160.0.8195.19 has neither the function nor the string. It still marks the element disabled on the same test (`IsUnplayable`). No launch flag can bring the text back. The measurements are in the ticket's plan.

## The rule

`runtime/media_notice.py` puts the name back from the tree's disabled mark, on the element and in the names made from contents that hold it. It tests no build number: a tree that has the notice is left as it is. It ends with the fleet's Edge: `test_a11_962_media_notice.py` fails once the primary rounds' records are of major version 160 or later.

## Before and after

One reading of `dev_loop.sh <out> --only 18107,18506,18685,18662,18518`, against pass `owner-6` (agreed units / units).

| page | 159 before → after | 160 before → after |
|---|---|---|
| 18107 | 322/326 → 323/326 | 317/326 → 320/326 |
| 18506 | 291/292 → 291/292 | 286/292 → 291/292 |
| 18685 | 260/270 → 262/270 | 259/270 → 262/270 |
| 18662 | 297/301 → 296/301 | 294/301 → 296/301 |
| 18518 | 150/151 → 150/151 | 149/151 → 150/151 |

On 160 the 19 misses that name the notice and that 159 gets right are gone. Those left that expect it are 18662 `formFields` 33 and 18685 stops 87 and 88, in both builds. 18685 stop 74 was a miss before and still is (the carousel's slide, out of scope): both builds now predict the notice there, 159 without the rule acting. The six guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.

## Misses gained that do not name the notice

18107, 18506 and 18662 were read a second time with the rule switched off (`media_notice.restore` returning at once), on the same commit.

* 18662 stop 1, both builds (the one unit more on 159): gained without the rule too.
* 18506 stop 6, both builds: gained without the rule too. Stops 0 and 1 are gained without the rule and not with it.
* 18107, stops of one frame's document (15 to 25): which of them miss differs between readings, with and without the rule, and in both builds.
* 18662 `formFields` 15 is missed in every reading. With the rule it is counted as having no counterpart, because its neighbours 16 and 17 now agree.

## Not reached

* A failed video under `aria-disabled` keeps 160's name.
* A failed video inside `aria-hidden` content is not in the tree.
* A name or description taken from a `<label>`, `aria-labelledby` or `aria-describedby` that holds a failed video lacks the notice.
* A section that is named only while focused, and holds a failed video and other text, takes the browser's own `axName`.
* A playable video under a custom element that the tree leaves out and that is disabled by its `ElementInternals` would be taken for a failed one.
