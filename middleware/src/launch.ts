/**
 * The flags the emulator's browser needs: `--force-renderer-accessibility`, and `--remote-debugging-port`, the second door to the browser that cdp.py reads the trees and the keys through (Playwright keeps its own, a pipe).
 * The port is 0, so the browser chooses one that nothing else holds and writes it into its profile folder: a port chosen for it here could be taken by another run before the browser bound it, and that run's runtime
 * then read this browser (A11-945). `--foresay-browser` is a switch Chromium ignores and says back (`SystemInfo.getInfo`): by it the runtime knows the browser is its worker's (own_browser.py).
 * The browser is the team's, whichever it launches: nothing here loads an extension or names a channel, so the flags work in Playwright's headless shell, in its full Chromium, in a branded browser, and in the contexts
 * a suite opens itself with `browser.newContext()`.
 */
export function browserArgs(mark: string): string[] {
  return ["--force-renderer-accessibility", "--remote-debugging-port=0", `--foresay-browser=${mark}`];
}

/** The setting that used to choose a tree source. There is one source now, the DevTools port, so the setting does nothing. */
export const TREE_SETTING = "ANNOUNCEMENT_EMULATOR_TREE";

/** What a run says when a setting that used to choose a tree source is still set (a CI file written before there was one source): the run goes on and the setting changes nothing, so no setup breaks. Null when it is not set. */
export function treeSettingNote(env: NodeJS.ProcessEnv = process.env): string | null {
  const given = env[TREE_SETTING];
  return given ? `foresay: ${TREE_SETTING}=${given} is ignored: the DevTools port is the only tree source, on every operating system.` : null;
}
