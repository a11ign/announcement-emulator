/**
 * Chromium 160 leaves an `<img>` whose `alt` is white space only out of its accessibility tree, as it does one with `alt=""` (`AXNodeObject::ShouldIncludeBasedOnSemantics`, ax_node_object.cc 1237 to 1256 of 160.0.8195.19, the feature
 * `AccessibilityWhitespaceOnlyAltIsEmpty`). The browser NVDA is measured against (Edge 156) keeps it: the graphic, the link round it and every name made from what holds it. So the feature is switched off, and the browser's own older rule
 * runs (A11-1053). It changes nothing the page sees, an older browser does not know the name and ignores it, and Chromium adds a second `--disable-blink-features` of the team's own to this one.
 * When the measured Edge is 160 or later, check what NVDA says there and remove this (runtime/test_a11_1053_whitespace_alt.py fails then, to say so).
 */
export const KEEPS_WHITESPACE_ALT_IMAGES = "--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty";

/**
 * The flags the emulator's browser needs: `--force-renderer-accessibility`, and `--remote-debugging-port`, the second door to the browser that cdp.py reads the trees and the keys through (Playwright keeps its own, a pipe).
 * The port is 0, so the browser chooses one that nothing else holds and writes it into its profile folder: a port chosen for it here could be taken by another run before the browser bound it, and that run's runtime
 * then read this browser (A11-945). `--foresay-browser` is a switch Chromium ignores and says back (`SystemInfo.getInfo`): by it the runtime knows the browser is its worker's (own_browser.py).
 * The browser is the team's, whichever it launches: nothing here loads an extension or names a channel, so the flags work in Playwright's headless shell, in its full Chromium, in a branded browser, and in the contexts
 * a suite opens itself with `browser.newContext()`.
 */
export function browserArgs(mark: string): string[] {
  return ["--force-renderer-accessibility", "--remote-debugging-port=0", `--foresay-browser=${mark}`, KEEPS_WHITESPACE_ALT_IMAGES];
}

/** The setting that used to choose a tree source. There is one source now, the DevTools port, so the setting does nothing. */
export const TREE_SETTING = "ANNOUNCEMENT_EMULATOR_TREE";

/** What a run says when a setting that used to choose a tree source is still set (a CI file written before there was one source): the run goes on and the setting changes nothing, so no setup breaks. Null when it is not set. */
export function treeSettingNote(environment: NodeJS.ProcessEnv = process.env): string | null {
  const given = environment[TREE_SETTING];
  return given ? `foresay: ${TREE_SETTING}=${given} is ignored: the DevTools port is the only tree source, on every operating system.` : null;
}
