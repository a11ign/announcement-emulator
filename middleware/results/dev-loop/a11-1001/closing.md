# A11-1001, step 1: `predict.py` and `cdp.py` split by subject

No code changed, only where it is. `axtree.py` is step 2. Base: `d406c48`. Counts and ports only.

## The proof

* **Moved only.** `moved_only.py d406c48`: 314 definitions of `predict.py` and 64 of `cdp.py` compared by `ast.dump`, each in the new files once, none new. Allowed: `clock.time` for `time`, `HERE` one folder further up, the class headers and the imports. Eleven docstrings name a new file. `LISTENER` and `PAGE_FACTS_JS` are the same bytes. No new file has 500 lines. It failed, as it should, on a changed constant and on a changed `LISTENER`.
* **Tests.** The same test names as on the base: 1726 of `runtime`, 1772 of `agreement`. Both suites pass with NVDA 2026.3.2, one process a file.
* **Replay.** `replay_equal.py <checkout of d406c48> --control`: 20 recordings, 30 pages in each of 159.0.8154.6 and 160.0.8195.19 (the six guard pages and 24 others), every one the same bytes once `ms`, `speechMs` and `sweepMs` are zeroed. The base against itself is the same too.

## The last 40 fixes (`fix_pairs.py`)

A fix is the commits of one ticket key that changed either file, as the plan counted them:

```
40 fixes, 780 pairs
before: 676 pairs meet in one file
after: 379 pairs meet in one file
after, by file (fixes that changed it, pairs that meet in it):
  predictor/snapshots.py	18	153
  predictor/focus_moves.py	13	78
  predictor/page_events.py	13	78
  predictor/predictor.py	11	55
  predictor/off_screen.py	10	45
  predictor/page_states.py	10	45
  page_script.py	10	45
  predictor/page.py	10	45
  predictor/answers.py	9	36
  cdp.py	8	28
  predictor/as_at_focus.py	7	21
  predictor/tabs.py	6	15
  predictor/trees.py	6	15
  predictor/keys.py	6	15
  predictor/read_again.py	5	10
  predictor/matching.py	5	10
  predictor/names.py	4	6
  predictor/scrolling.py	3	3
  frame_listening.py	3	3
  predictor/quiet.py	3	3
  predictor/speaking.py	2	1
  resolution.py	2	1
  predictor/lost_events.py	2	1
  predictor/modals.py	2	1
  predictor/sweeps.py	2	1
  predictor/nvda.py	2	1
  predictor/walks.py	1	0
  predictor/alerts.py	1	0
```

Counting only the commits whose subject starts `fix`: 672 pairs before, 310 after.

## Old to new

`predict.py` is gone and its names are in `runtime/predictor/`. A queued plan that names `predict.py` or `cdp.py` is read against this table.

| was in | is now in | names (`()` marks a method) |
|---|---|---|
| `cdp.py` | `cdp.py` | `PAGE_CLOCK_TOLERANCE_MS` `stamp_time` `read_time` `LOAD_SAID_TWICE` `RAW_LOG` `CONVERSATION_LOG` `PROFILE_LOG` `browser_build` `__init__()` `_connect()` `_run()` `_handle()` `_detached()` `_detach_all()` `_attached()` `_drop_reader()` `_forget_session()` `_forget_target()` `_tell_closed()` `_deliver()` `_carried_away()` `_release()` `_flush()` `busy()` `undelivered()` `_page_number()` `_resolve()` `_want()` `_read()` `_process_of()` `_process_wants()` `_read_apart()` `_read_here()` `wait_for_first_reads()` `_tell()` `_heard()` `_account()` `_keep()` `_talk()` `_profile()` `_trees()` `_page_trees()` `_serve()` `_read_and_hand_on()` `_ask_page_facts()` `_read_failed()` `stop()` `join()` |
| `cdp.py` | `frame_listening.py` | `LISTEN_TRIES` `_install()` `_install_frame()` `_run_listener()` `_check_frames()` `_loaded_frame()` `_check_heard()` `_ask_heard()` `_cure()` `_evaluate_in()` `_note_focus()` `_read_frame()` |
| `cdp.py` | `page_script.py` | `LISTENER` `PAGE_FACTS_JS` |
| `cdp.py` | `resolution.py` | `Resolution` |
| `predict.py` | `predictor/alerts.py` | `alert_the_new()` `raise_alert_event()` `say_unseen_alerts()` `note_alert()` |
| `predict.py` | `predictor/answers.py` | `answer()` `answer_focus()` `tree_that_shows()` `on_key()` |
| `predict.py` | `predictor/as_at_focus.py` | `NUMBER` `focused_on` `with_number_selected` `with_tab_selected` `shown_on_focus` `before_typing` `without_removed_placeholder` `with_node_told` `not_yet_shut` `of_kind` `set_as_at_focus` `with_holders_sized` |
| `predict.py` | `predictor/clock.py` | `is_time` |
| `predict.py` | `predictor/focus_moves.py` | `PASSED_OVER_IN_BROWSE_MODE` `sampled_focus()` `hold_first_focus()` `tell_held_focus()` `move_focus()` `tell_move_or_lose_it()` |
| `predict.py` | `predictor/keys.py` | `KEY_READS` `LOAD_READS` `read_for_a_key` `MODIFIER_KEYS` `keys_pressed` `two_keys_pressed` `opened_at_the_focus` `read_over_the_move` `tree_has_come` `read_as_it_happened` `next_focus_move` `focus_has_left` `tree_before_the_key` `TAB_FOCUS_MS` `CHANGES_A_NUMBER` `tabbed_to` `TYPING_KEPT` `note_typed` `is_typing` `typed_after` |
| `predict.py` | `predictor/lost_events.py` | `AWAIT_TREE_MS` `answer_before_leaving()` `answer_before_replacing()` `lose_replaced()` `left_behind()` `awaiting_tree()` `report_lost()` `record_lost()` `give_up()` `lose_unanswered()` |
| `predict.py` | `predictor/matching.py` | `UNANSWERED` `unanswered` `tells_something` `says_the_focus` `says_the_document` `document_the_key_says` `match_focus` `acts_on_the_focus` `of_another_document` `held_before` `focused_within` `grafted_focus` `focused_of` `focus_facts` |
| `predict.py` | `predictor/modals.py` | `NOTICE_BEFORE_THE_READ_MS` `DIALOG_ROLES` `behind_a_modal_dialog` `rooted_at_the_dialog` `dialog_with_the_focus` `left_the_dialog` `focused_dialog_uid` `not_the_dialog_s_reading` `not_what_nvda_reads` `opened_after_the_read` `dialog_over_a_larger_page` `hides_the_page` `notice_opened_over_the_page` `ModalReport` `NO_MODAL_REPORT` |
| `predict.py` | `predictor/names.py` | `DRAWN_FROM` `NO_PART_OF_A_NAME` `SKIPPED_IN_A_NAME` `VALUED` `OWN_NAME` `NAMED_WHILE_FOCUSED` `normal` `squashed` `named_while_focused` `redrawn` `drawn_on_focus` `left_out_of_a_name` `named_from_contents` `named_on_focus` `named_when_overridden` `named_by_contents_when_focused` `described_on_focus` |
| `predict.py` | `predictor/nvda.py` | `HERE` `ROOT` `JS_SPACE` `as_logged` `phrase` `placeholder_to_keep` `SnapshotSession` `SweepSession` `boot_nvda` |
| `predict.py` | `predictor/off_screen.py` | `view_moved` `stays_clipped` `SCROLL_SETTLED_MS` `waits_for_scroll` `out_of_view` `stays_off_screen` `is_off` `arrived_off_screen` `in_a_frame_left_off_screen` `frame_of_document` `scrolls_into_view_in_its_frame` `seen_on_screen` `shut_in` `came_on_screen` `stood_still` `right_of_the_window` `is_point` `focus_geometry` `geometry_in` |
| `predict.py` | `predictor/page.py` | `SETTLE_MS` `LATE_FOCUS_MS` `Page` `NEXT_MOVE` `SCROLLING` |
| `predict.py` | `predictor/page_events.py` | `KEPT_TREES` `hear()` `drop_trees()` `on_page_event()` `note_modal()` `forget_modal()` `note_page_time()` `refuse_event()` `page_at()` `page_of()` `page_typed_on()` `page_left()` `events_until()` `settle_events()` `tell_dialogs()` `observed()` |
| `predict.py` | `predictor/page_states.py` | `STATE_QUIET` `BUSY_HOLD` `LATE_SWEEPS` `LATE_GROWTH_SWEEPS` `begin_state()` `keep_scrolled_trees()` `dialog_read_from()` `key_heard_before()` `walked_for()` `opened_by_the_keys()` `keep_in_state()` `end_state()` `late_tree()` `late_state()` `sweep_at_rest()` `seen_now()` `settle_before()` `settle_states()` `sweep_dialog()` |
| `predict.py` | `predictor/predictor.py` | `__init__()` `release_closed()` `release()` `forget_page()` `restart()` `finish()` `abandon()` `guarded()` `totals()` |
| `predict.py` | `predictor/quiet.py` | `Quiet` `quiet_of` `taken_by_the_scroll` `not_yet_back` `scrolled_on` `left_by_a_scroll` |
| `predict.py` | `predictor/read_again.py` | `ALWAYS_RENDERED_AGAIN` `UPDATES_ITS_PARENT` `RENDERS_ITS_CHILDREN_AGAIN` `NOT_REUSED_AFTER_A_CHANGE_BEFORE_IT` `SELECTS_ITS_ITEMS` `RAISES_AN_EVENT` `BROUGHT_BY_THE_SCROLL` `SILENT_STATES` `EXPANSION_STATES` `share_nodes` `share_values` `keep_read_actions` `window_bottom` `brought_by_the_scroll` `with_expansion_as_before` `with_expansion_of` `no_key_read_yet` `holds_most_of_the_page` `is_click` `identity` `by_identity` `rendered_again` `is_reused` `with_invalid_parents` `changed_nodes` `told_of` `platform_children` `held_by` `platform_places` |
| `predict.py` | `predictor/scrolling.py` | `stays_in_the_window` `repeats_navigation` `parts_shown_by_scrolling` `top_links_of` `with_what_scrolling_shows` `WALKED_UP_ONCE` `needs_a_scroll` `nodes_under` `buttons_in_the_same_place` `swapped_walking_up` `with_swapped_buttons` `unmet_walking_up` `SAME_PLACE` |
| `predict.py` | `predictor/snapshots.py` | `on_snapshot()` `name_the_focus()` |
| `predict.py` | `predictor/speaking.py` | `emit()` `spoken_since()` `speak()` `repeat_focus()` `muted()` `document_for()` `read_from()` `node_info()` `load_speech()` `speak_live()` `give_the_document_the_focus_unheard()` |
| `predict.py` | `predictor/sweeps.py` | `PAGE_SWEEP_LIMIT` `schedule_sweep()` `refuse_sweep()` `share_walk()` `run_sweep()` `collect_sweeps()` `sweeps_late()` `on_swept()` `lose_sweeper()` `sweeper_failed()` `fail_walk()` `record_not_made()` `record_walk()` `retried()` `record_sweep()` `skip_state()` |
| `predict.py` | `predictor/tabs.py` | `moved_after_the_tab()` `tell_silent_tab()` `take_nvdas_focus()` `stop_the_page_may_drop()` `tell_focus_left()` `tab_from_the_caret()` `tab_target_of()` `tab_override()` `return_to_the_browsers_focus()` |
| `predict.py` | `predictor/trees.py` | `TEXT_NODES` `without_aria_hidden` `with_ancestors` `without_children` `with_parts` `without_elements` `renumbered_tree` `scrolled_to` `by_uid` `focus_node` `alerts_of` `frames_of` `index_children` `swept_nodes` `tree_signature` `sweep_key` `CAPTURE_FIELDS` `DIAGNOSTIC_FIELDS` `tree_digest` `content_nodes` `LISTED_ROLES` `listed_signature` `root_children` `is_invisible` `holding` `without_fragment` `moved_to` `holds_dom_nodes` `address_of` `subtree` `SCROLL_LIMIT_MS` `same_view` `trees_around` `node_of` `node_of_element` `trees_since` `tree_in_force` |
| `predict.py` | `predictor/walks.py` | `NEAR_EMPTY_ITEMS` `PAGE_CONTENT_NODES` `describe_tree` `nearly_empty` `about_state` `Request` `Walk` `Retell` |

# A11-1001, step 2: `axtree.py` split by subject

No code changed, only where it is. Base: `78d7c13`.

## The proof

* **Moved only.** `moved_only.py 78d7c13`: 106 definitions of `axtree.py` compared by `ast.dump`, each in the new files once, none new. Allowed: the class header and the imports. `PAGE_JS` and `LABELS_JS` are the same bytes. No new file has 500 lines. It failed, as it should, on a changed constant and on a changed `LABELS_JS`.
* **Callers.** `focus_tree.py`, `frame_listening.py`, `incremental.py` and `resolution.py` have the same `ast.dump` as before once the module a name is read from is put back to `axtree` and the imports are left out.
* **Tests.** The same test names as on the base: 1726 of `runtime`, 1772 of `agreement`. Both pass with NVDA's source. `test_dev_loop_ends.py`, which this does not touch, failed once under the parallel run (a cgroup that had not ended after 10 s) and passed alone.
* **Replay.** `replay_equal.py <checkout of 78d7c13> --control`: 18 recordings, 30 pages in each of 159.0.8154.6 and 160.0.8195.19 (the six guard pages and 24 others), every one the same bytes once `ms`, `speechMs` and `sweepMs` are zeroed. The base against itself is the same too. A replay starts from converted trees, so it does not run `axtree.py`.
* **Conversion.** The 23 browser answers in `runtime/fixtures/*.json.gz`, converted with `retain=True` on the base and on this tree, give the same bytes.

## The last fixes to `axtree.py` (`fix_pairs.py 78d7c13`)

Git has 25 fixes to it, not 40:

```
25 fixes, 300 pairs
before: 300 pairs meet in one file
after: 248 pairs meet in one file
after, by file (fixes that changed it, pairs that meet in it):
  axtree.py	21	210
  page_dom.py	13	78
  node_facts.py	8	28
  tree_sets.py	6	15
  page_raw.py	6	15
  node_words.py	2	1
```

Counting only the commits whose subject starts `fix`: 231 pairs before, 185 after. The gain is small: 21 of the 25 fixes touch the conversion itself (`Converter.convert` and `Converter.node` and what they call), which stays one file.

## Old to new

A queued plan that names `axtree.py` is read against this table. `Converter` inherits `TreeSets`, so its methods are still its own.

| is now in | names (`()` marks a method) |
|---|---|
| `axtree.py` | `IMAGE_PROMPT` `UNLABELLED_GRAPHIC` `NAMING_ATTRIBUTES` `SMALLEST_DESCRIBED_IMAGE` `Unpatchable` `MISSING` `INTERNAL` `PATCHABLE` `TEXTUAL` `with_top_links` `element_name` `Retained` `__init__()` `uid()` `convert()` `top_links()` `goes_to_the_top()` `top_link_nodes()` `patch()` `remake()` `scroll()` `node()` `refers_to_its_own_document()` `native_action()` `action_verb()` `ancestors()` `relations()` `is_offered_a_description()` `offer_image_description()` `title_refused_frames()` `defaults()` `counts()` `text_marks()` `containers()` |
| `page_raw.py` | `STYLES` `PAGE_JS` `frame_ids` `prefix_frames` `fetch` `NATIVE_CLICK_TAGS` `LABELS_JS` `label_listeners` `document_language` |
| `page_dom.py` | `UNCLIPPING_DISPLAYS` `REQUIRABLE_TAGS` `UNREQUIRABLE_INPUTS` `MOVING_STYLES` `FILTER_STYLES` `HOLDING_CONTAINMENTS` `is_point_box` `is_offscreen` `union` `shown_by_children` `passes_by` `holds_fixed` `clips` `overflows` `clips_both_ways` `common_area` `is_required` `is_aria_hidden` `Dom` |
| `node_words.py` | `WORD` `SENTENCE_END` `MARKS` `MARKED` `MARKED_LIMIT` `MARKED_LONGEST` `remember` `word_bounds` `sentence_starts` |
| `node_facts.py` | `HERE` `ROLES` `ADDED_ROLES` `role_of` `ACTION_VERB` `RANGE_ROLES` `CHECKABLE` `CLICK_INPUTS` `SET_LIKE` `XML_ROLE_NODES` `ITEM_LIKE` `SET_TRANSPARENT` `ITEMS_OF` `item_matches` `CELL_ROLES` `ROW_GROUP_TAGS` `MAX_COLSPAN` `TABLE_ROLES` `SELECTING_CONTAINERS` `TEXT_FIELDS` `COLOURS` `argb` `SIZES` `px` `description_from` `name_from` `LABEL_SOURCES` `title_under_empty_label` |
| `tree_sets.py` | `number()` `span()` `table()` `table_grid()` `sets()` `tabs_selected_by_focus()` `details_groups()` `radio_groups()` `select_position()` |
