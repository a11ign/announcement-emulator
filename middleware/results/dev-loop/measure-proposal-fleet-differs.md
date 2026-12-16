# Proposal: how the measure counts a unit the fleet does not repeat

**For the owner's decision. Merging this file changes nothing in the measure.** Asked for by the ticket's [Decisions of 2026-12-16](https://linear.app/a11ign/issue/A11-627/featmiddleware-a-fix-and-measure-loop-on-the-captured-development-set), "After pass 21 (PR #109)". Every figure here is a DEVELOPMENT figure on SEEN pages.

## What the measure does today

A unit on which the fleet's two captures disagree is **in no figure and is no miss** (`fleet-differs`, A11-621; `rates.json` lists them as `fleetDiffers`). On the frozen development pages that is 426 units, of which 26 differ by `off screen` alone.

So the measure already does not count what the fleet does not repeat.

## Why it came up

On pages that scroll smoothly the two captures disagree about `off screen` on 31 of the 66 Tab stops where either says it, and on none of 110 elsewhere. Two captures of a race agree by chance part of the time, so some stops that both captures agree on are likely racy too, and those are counted.

## The choices

Figures are main's runtime, one reading (pass 19c).

| | rule | Linux 160 | Linux 159 |
|---|---|---|---|
| **A** | keep: leave a disagreeing unit out | 93.17% (8815 of 9461) | 93.41% (8838 of 9462) |
| **B** | accept either capture's answer on a disagreeing unit | 92.75% (9170 of 9887) | 92.76% (9172 of 9888) |
| **C** | on a smooth-scrolling page, a difference in `off screen` alone agrees, whether or not the captures differ | 93.49% (8845 of 9461) | 93.71% (8867 of 9462) |

- **B lowers the figure.** It brings the 426 units back into the count, and 71 of them on 160 (92 on 159) match neither capture, so they become misses. (Which capture a prediction matches is worked out from the figure's own alignment, so B's counts are close, not exact.)
- **C raises it,** by about 0.3 points (29 or 30 units: the fleet says `off screen` on 26, Foresay on the rest). It covers the stops the captures agree on by chance. It also forgives a real mistake of Foresay's on such a page, and the measure would need each page's `scroll-behavior`, which it does not read today.
- **D, not measured:** capture three or more times and leave out every unit that is not repeated. It costs that much more fleet time.

## Recommendation: A

Keep the measure as it is. The fleet's disagreements are already left out, B counts them against Foresay, and C is a rule that raises the figure on a guess about which agreeing stops are racy. `off screen` is parked until the fleet is at 1920x1080 (A11-643), where most of these scrolls do not happen. If the class is still there, D on the smooth pages alone would show more of which stops are racy.

**What a decision for B or C needs:** a change to `middleware/agreement/` with its tests, in its own pull request.
