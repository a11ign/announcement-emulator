/** What is limited in what is heard of a page that was open before Foresay came: one table, so that each limit is worded once. None of them refuses the attach. */
import { majorOf, oldestMajor } from "../browsers/browsers.ts";
import { KEEPS_WHITESPACE_ALT_IMAGES } from "../launch.ts";
import { loadSupported } from "../supported.ts";
import type { Missing } from "./limitations.types.ts";

/** Of every attached page, whatever browser it is in. */
const ALWAYS = [
  "the page was open before Foresay came: its load was not heard",
  "links the browser's profile had visited before are not known to be visited",
];

const SLOWED = "a page behind another window may be slowed, and what it then does is heard late or not at all";

/** What each flag of Foresay's own changes where the browser was started without it, and from which Chromium on it means anything. */
const MISSING: Missing[] = [
  { flag: "--force-renderer-accessibility", changes: "the browser builds its accessibility tree only once asked, which is not how the measured agreement ran" },
  { flag: KEEPS_WHITESPACE_ALT_IMAGES, since: 160, changes: "an image whose alternative text is only spaces is left out, with the name it would give a link around it" },
  { flag: "--disable-background-timer-throttling", changes: SLOWED },
  { flag: "--disable-backgrounding-occluded-windows", changes: SLOWED },
  { flag: "--disable-renderer-backgrounding", changes: SLOWED },
];

/** The limits of a browser of `build` that was started with `flags`, of Foresay's own. A `build` that is not told is taken for a new one. */
export function limitationsOf(flags: string[], build: string | null): string[] {
  const major = build === null ? Infinity : majorOf(build);
  const missing = MISSING.filter(({ flag, since = 0 }) => !flags.includes(flag) && major >= since);
  const told = missing.map(({ flag, changes }) => `the browser was not started with ${flag}: ${changes}`);
  const oldest = oldestMajor(loadSupported().list);
  const unmeasured = major < oldest ? [`this browser is older than any the agreement was measured with (Chromium ${oldest})`] : [];
  return [...ALWAYS, ...told, ...unmeasured];
}
