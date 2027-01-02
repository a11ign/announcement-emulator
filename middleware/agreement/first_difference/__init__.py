"""A11-1297: the earliest place where Foresay and NVDA part, for one missed unit.

Each miss is walked through seven places, from the key to the scorer (`places`), and at each the answer is `equal`, `different` or `not recorded`. It is built on the parts that exist and changes none of them:
`box_tree` (the box's record, its buffer, the put-back), `miss_groups`' table of units and the pass's recording. `places` and `match` are the rules, `sides` reads the two readers, `walk` fills the places, `swap` puts a value back.

    python3 -m first_difference <capture or job folder> <pass dir> [--port P] [--unit CHANNEL N] [--build B] [--json FILE]

What it prints and writes holds the pages' words: it stays on the host (ADR 0047). Importing it sets the same path as `box_tree`."""
import box_tree      # noqa: F401  (sets the path to emu, q3, middleware/runtime and this folder)
