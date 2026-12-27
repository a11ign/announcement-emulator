# The `name` units by cause, and the rule fixed (A11-1055)

Ports, units and counts only. No page's words.

## Split

| Cause | Ports and units | State |
|---|---|---|
| A. NVDA's buffer keeps words that no event told it had changed | 18170 `formFields` 1 unit (index 11) and `landmarks` 1 (index 2), both builds | the rule is fixed here; 18170 does not move, see below |
| B. Radio buttons with no name: position in the group | 19133 `stops` 21-26 (exam 8) | fixed on main by A11-1040 |
| C. A script changed the label between the two readings | 19088, five units (exam 8, 159) | timing; a name change raises an event |
| D. A description the page adds while the element has the focus | 18180 (159) | **moved by this rule**: no event tells the buffer of the added description, so its lists no longer say it (table below) |
| E. A select's value, empty for part of the load | 18602 `formFields` 0 (both builds) | value and timing |
| F. Not a name | 18151, 18712, 18141 | live |
| G. Not established | 18518 `formFields` 7 (both builds) | live |

`clickable` has the same kind of rule, already in place (`keep_read_actions`, A11-883). Its remaining misses are about when a listener was added, not this cause, and are left.

## The rule, from the source

NVDA's buffer reads a node's properties when it renders the node, and renders it again on the events of `renderThread_winEventProcHook` (`nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:1404-1422`). Chromium's `BrowserAccessibilityManagerWin::FireGeneratedEvent` (159.0.8154.6 and 160.0.8195.19), over `AXEventGenerator`:

| Property | Event NVDA hears | |
|---|---|---|
| name (from an attribute) | name change | rendered again |
| value (text field, select, range) | value change | rendered again |
| checked, selected, restriction, hasPopup, busy | state change | rendered again |
| ariaCurrentState, sortDirection (table headers) | object attribute change | rendered again |
| role | `IA2_EVENT_ROLE_CHANGED`, which NVDA does not hear | left as before (A11-920) |
| description | none (UI Automation) | **kept** |
| placeholder | none (UI Automation) | **kept** |
| invalidState, hierarchicalLevel | none (UI Automation) | **kept** |
| roleDescription, autoComplete | none | **kept** |
| liveStatus, liveAtomic, liveRelevant | none | no list says them: not kept |

A list says a kept property as the buffer read it (`SweepSession`), and a focus says it as it is.

## 18170: the test of the cause

A `MutationObserver` on the saved page, three loads: the field is replaced by a new element with the old placeholder, and the placeholder is then changed in place on that element 200 to 590 ms later, before the `load` event. No tree Foresay read holds that element with the old words (the trees are about a second apart), so there is nothing to keep, and its units do not move. That the boxes' buffer was rendered inside that window is an inference. Nothing is added for this page.

## Pages before and after

The pages the change touches were found in the recordings of pass `owner-12` (commit `ce16e1a4`, both builds): those where a kept property, or a property no longer counted as an event, differs between two trees for the same node of a loaded document. They are 18102, 18104, 18109, 18133, 18139, 18140, 18158, 18180, 18181, 18182, 18502, 18505, 18515, 18602, 18679, 18702, 18708, 18710 and 18712, and 18170 for the split. No recorded page reveals an element from `aria-hidden`.

`compare_replays.py` over the 16 recordings that hold them (`main` at `7ba73696` against this change): 11 recordings are the same, and in 5 the lists differ, on **18109, 18180 and 18505** alone. Every other port above is unchanged.

Those three and 18170 were then scored with `replay_pass.sh --only`, on a tree of the recording commit plus this change's three predictor files (`main` has since changed the browser's side, which a scored replay refuses). Before is the recorded reading, after is the replay. Agreed units of all units:

| Port | 160 before | 160 after | 159 before | 159 after |
|---|---|---|---|---|
| 18109 | 230/230 | 230/230 | 227/230 | 227/230 |
| 18170 | 68/81 | 68/81 | 68/81 | 68/81 |
| 18180 | 105/106 | 105/106 | 101/106 | **105/106** |
| 18505 | 209/209 | 209/209 | 209/209 | 209/209 |

Gained on 18180 (159): `graphics` 4, `landmarks` 1, `links` 27, `lists` 0. No unit that agreed before is lost, on these pages or on the other pages of the replayed recordings (18100-18116, 18158-18182, 18500, 18506-18540, 18600-18689: no miss gained).

## For later

* `middleware/agreement/changed_pages.py` `NEEDS` has no row for `keep_read_words` or `keep_unless_rendered_again`, so `--changed` refuses a change to them and asks for the ports to be named. A row needs a kind of page it can tell (a silent property that differs between two trees), which `HOLDS` has none of.
