# A11-947, A11-1177: the run's turn at the host's two reading slots (reading_turn.py), taken by the run itself inside its scope. Sourced by dev_loop.sh and production_exam.sh (POSIX sh). The caller sets HERE, HOME_DIR (its loop or
# exam home), LOCK and LOCK2 (the two slots), ALONE (non-empty: it never reads beside another) and, for what nothing may join, BOTH_SLOTS (both slots are held and slot 1's file is left empty).
#
# The home's own lock (7), then slot 1 (9), or slot 2 (8) beside a reading that wrote its PID and shards in slot 1's file, with ROOM shards at most (reading_turn.py's SHARDS_AT_ONCE). The locks are held while this shell
# or a reading of its runs (the servers it starts close them). A reading in slot 2 takes slot 1 as soon as it is free (`promote`, whose PID is PROMOTER and which the caller stops as it ends), so that a script from before
# two could run does not start beside it.
#
# A11-1197: a queued reading (reading_turn.py's `queued_reading`: the cluster's queue holds its copies back) takes slot 1 SHARED, beside any number of others, and writes nothing in it: SLOT, ROOM and PROMOTER stay empty. A script from
# before this takes slot 1 exclusively, so each waits for the other. The shared hold is waited for a moment, since a look at whether the slot is held takes it for one.
SLOT=""; PROMOTER=""; ROOM=""

# take_turn <the most shards this reading takes>
take_turn() {
  mkdir -p "$HOME/.local/share/a11ign" "$HOME_DIR"
  exec 7>> "$HOME_DIR/reading.lock"; flock -n 7 || return 1
  exec 9>> "$LOCK"      # appended to: opening it empties nothing that a holder wrote
  shards="$1"
  [ -z "${ATOMAUT_BUDGET_JOBS:-}" ] || [ "$shards" -le 8 ] || ALONE=1      # A11-1090: the memory of more than 8 copies was measured alone
  ! python3 "$HERE/reading_turn.py" mine "$LOCK" || return 0      # A11-1057: inside the turn capacity.py holds: no slot is taken, and SLOT stays empty
  if [ "$(python3 "$HERE/reading_turn.py" queued "$0")" = queued ]; then
    flock -s -w 5 9 && flock -s -w 5 "$LOCK2" true || return 1
    return 0
  fi
  if flock -n 9; then
    if [ -n "${BOTH_SLOTS:-}" ]; then
      exec 8>> "$LOCK2"; flock -n 8 || return 1
      : > "$LOCK"
    else
      flock -n "$LOCK2" true || return 1      # slot 2's reading is about to take this one
      echo "$$ $shards" > "$LOCK"
    fi
    SLOT=1; return 0
  fi
  [ -z "$ALONE" ] || return 1
  ROOM="$(python3 "$HERE/reading_turn.py" beside "$LOCK")" || return 1
  exec 8>> "$LOCK2"; flock -n 8 || return 1
  SLOT=2
  [ "$shards" -le "$ROOM" ] || shards="$ROOM"
  python3 "$HERE/reading_turn.py" promote "$$" "$shards" > /dev/null 2>&1 &
  PROMOTER=$!
}

# take_turn, or the run ends: with 76 (reading_turn.py's LOST_TURN) where reading_turn.py waits above it, with 2 where nothing does. A run that has its slot leaves the line (A11-1170)
turn_or_end() {
  if ! take_turn "$1"; then
    [ "${DEV_LOOP_TURN:-}" != waits ] || exit 76      # taken between the wait and here: reading_turn.py gives the lease back and waits again
    exec 7>&- 8>&- 9>&-      # this run's own locks, so that it is not named among the holders
    echo "${0##*/}: another reading is running: $(python3 "$HERE/reading_turn.py" holder "$HOME_DIR/reading.lock" "$LOCK" "$LOCK2")" >&2; exit 2
  fi
  [ -z "${DEV_LOOP_PLACE:-}" ] || rm -f "${DEV_LOOP_PLACE:?}"
  unset DEV_LOOP_PLACE
}
