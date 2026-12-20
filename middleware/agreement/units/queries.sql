-- The saved queries of the table of units, run by name: `node units.mjs query <out> <name>` (README.md says what each column is).
-- Each starts at a `-- name:` line. `@a` and `@b` are columns of the table, given as `--a` and `--b`.

-- name: misses-by-class
-- Misses by class and page.
SELECT round, build, reading, class, address, count(*) AS misses
FROM units
WHERE verdict = 'miss'
GROUP BY ALL
ORDER BY misses DESC, round, build, reading, class, address

-- name: two-by-two
-- How many units hold each pair of values of two columns: `--a` down, `--b` across.
PIVOT (SELECT @a, coalesce(CAST(@b AS VARCHAR), 'null') AS across FROM units)
ON across USING count(*)
GROUP BY @a
ORDER BY @a

-- name: fleet-disagrees
-- Units whose two fleet captures were not told the same.
SELECT DISTINCT round, address, channel, i, fleet_text_1, fleet_text_2
FROM units
WHERE NOT fleet_agrees
ORDER BY round, address, channel, i

-- name: smooth-scroll
-- Stops off the screen at the key press that the scroll then brought into the window, by the computed `scroll-behavior` the viewport takes (`html`'s) and by whether the fleet said `off screen` (A11-627, PR #109).
-- Off the screen is the box outside the window, at the scroll position of each of the two trees. The tree in force at a press can be older than the last scroll (Tabs are 100 ms apart), and then a stop already in
-- view reads as off the screen: of the stops one move of the window brought in, only the first is counted (an element that came into a window that did not move is counted each time). Left out: a unit where
-- Foresay's stop is another control, and one whose two fleet captures differ on `off screen`.
WITH stops AS (
  SELECT *,
    before_width > 0 AND before_height > 0 AS boxed,
    before_top - before_scroll_y >= viewport_height OR before_top + before_height - before_scroll_y <= 0
      OR before_left - before_scroll_x >= viewport_width OR before_left + before_width - before_scroll_x <= 0 AS off_at_press,
    after_top - after_scroll_y >= viewport_height OR after_top + after_height - after_scroll_y <= 0
      OR after_left - after_scroll_x >= viewport_width OR after_left + after_width - after_scroll_x <= 0 AS off_after,
    after_scroll_x IS DISTINCT FROM before_scroll_x OR after_scroll_y IS DISTINCT FROM before_scroll_y AS window_moved
  FROM units
  WHERE channel = 'stops'
),
brought_in AS (
  SELECT *, row_number() OVER (PARTITION BY round, build, reading, address, window_moved, after_scroll_x, after_scroll_y ORDER BY i) AS of_this_move
  FROM stops
  WHERE boxed AND off_at_press AND NOT off_after
)
SELECT round, build, reading, coalesce(scroll_behavior_html = 'smooth', false) AS smooth_scroll,
  count(*) FILTER (WHERE fleet_says_off_screen) AS fleet_says_off_screen,
  count(*) FILTER (WHERE NOT fleet_says_off_screen) AS fleet_does_not
FROM brought_in
WHERE (of_this_move = 1 OR NOT window_moved) AND same_control
  AND (fleet_text_2 IS NULL OR contains(fleet_text_2, ', off screen') = fleet_says_off_screen)
GROUP BY ALL
ORDER BY round, build, reading, smooth_scroll DESC

-- name: dialog-drift
-- The fleet's stops inside a modal dialog that one side or both recorded (A11-742), by which side saw it, the verdict and whose a miss is: `both` is compared as usual, `fleet only` and `foresay only` are `page drift: dialog`.
SELECT round, build, reading, dialog, verdict, whose, count(*) AS units
FROM units
WHERE channel = 'stops' AND dialog IS NOT NULL
GROUP BY ALL
ORDER BY round, build, reading, dialog, verdict, whose
