# A11-1007: an element that arrives with the focus, and an image map's area

Development figures on seen pages (ADR 0047). Counts, ports, causes and short control names only.

**The four stops agree on both Chromium builds, and the guard pages lost nothing.**

## The four stops

`dev_loop.sh --only 18511,18125,18105 --record` (commit `d1fc84a3`), then `--only 18511,18125` again. Before: the full pass `owner-11`.

| page | build | units before | first reading | second reading |
|---|---|---|---|---|
| 18511 | 160 | 224 of 226 | 225 | 225 |
| 18511 | 159 | 223 of 226 | 225 | 226 |
| 18125 | 160 | 140 of 143 | 142 | 143 |
| 18125 | 159 | 140 of 143 | 143 | 143 |
| 18105 | both | 65 of 65 | 65 | not read |

* 18511 stops 83 and 84 gain `off screen`. 18125 stops 28 to 30 are `Visit, button`.
* Two other stops differ between readings and are not from the change: 18511 stop 21 (a slider's value, on 160 in both readings and on 159 in the first) and 18125 stop 16 (`off screen`, on 160 in the first reading only).
* Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained, the same units, in both readings.

## Why an area takes no focus

NVDA 2026.3.2 drops a focus event unless the object or an ancestor has the state focused (`NVDAObjects/IAccessible/__init__.py:874`). The probe shows that the areas of a shown image map are such objects. **Why Edge 156 raises no focus NVDA accepts is not shown**: its source was not read.

One small page of our own, two passes on two boxes (`fj-20261226T181348Z-152e0a`, NVDA 2026.3.2, Edge 156.0.4314.42), both passes the same:

| map | NVDA+Tab after the Tab to its area | the browse buffer |
|---|---|---|
| shown image, named | the button before, without `focused` | the graphic, no area |
| shown image, no `alt` | the button before | `Unlabelled graphic`, no area |
| shown image, `alt=""` | the button before | nothing |
| shown image, `role="img"`, named | the button before | the graphic, no area |
| image with `display: none` | the Tab does not reach its area | nothing |

So the condition is a shown image, and the browser focuses an area only then: `takes_no_focus` asks for the tag. It does not ask the buffer's leaf rule (`PN.is_leaf`), as the plan's first draft did: with `alt=""` the tree has no image above the area.

## Stops whose text changes

`owner-11`'s recordings, the predictor alone (`replay_to_the_cut`, no sweeps, NVDA 2026.3.2), `e5d12fb` against this change, every `focus` record's text and NVDA+Tab text. **Replayed: all 8 recordings (`pages-000` to `007`) of build 159.0.8154.6 and all 8 of build 160.0.8195.19.** The ticket's Decision of 19:08Z asks for 160 alone for what was left; 159 had finished by then. One `new` side, 159's `pages-000`, was replayed with the first version of the area rule; its 160 counterpart, with the final code, gives the same rows.

108 records differ on each build, the same on both:

| port | records a build | change | cause | the boxes |
|---|---|---|---|---|
| 18125 | 73 | no utterance, NVDA+Tab `Visit, button` | area | their walk says `Visit, button` (stops 28 to 30), then ends; the later Tabs have no box record |
| 18105 | 33 | no utterance, NVDA+Tab `Sitemap, link, linked` | area | **unchecked**: their walk ends before these Tabs |
| 18511 | 1 | NVDA+Tab gains `off screen` (stop 83) | arrives with the focus | the same text |
| 18516 | 1 | a `Loading, section` gains `off screen` | arrives with the focus, not shown, off the screen in the tree after | **unchecked**: their walk ends before it |

No record whose old text is among the boxes' stops lost it.

## Left as it was

* Shift+Tab from an area back to the element that kept NVDA's focus is no stop (NVDA drops the event as a duplicate; no capture walks backwards).
* Foresay's tree keeps the area link of an `alt=""` map, which the probe's boxes do not read. `PN.is_leaf` is unchanged.
