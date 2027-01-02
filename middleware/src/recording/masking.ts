/** Whether a runtime can mask typed text. */
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";

import { layout } from "../bundle.ts";
import { ForesayError } from "../session/errors.ts";

/** Refuses the runtime of `bundle` where it is from before it could mask typed text: a recording by it would hold what is typed. */
export function mustMask(bundle: string): void {
  const runtime = dirname(layout(bundle).runtime);
  if (existsSync(join(runtime, "typed_mask.py"))) return;
  throw new ForesayError("engine-missing", "this runtime cannot mask typed text, so nothing is recorded. Install the runtime this package pins: npx foresay install");
}
