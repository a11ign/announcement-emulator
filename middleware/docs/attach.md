# Attach to a browser that is open already

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

`foresay attach` watches **one page** of a browser that is already running on this machine, and prints the speech predicted for it as you use it. It opens, navigates and closes nothing. What it prints is a prediction: it is advisory and never evidence of what NVDA says.

## Start a browser with a debugging port

The browser has to be started with a debugging port. Give it a profile folder of its own: Chrome ignores the port for its default profile since version 136.

```sh
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.foresay-attach-profile" --force-renderer-accessibility
```

The program is `chromium`, `microsoft-edge` or the path of the application on your system.

**A debugging port gives full control of the browser, its signed-in sites included, to any program on this machine.** Start a browser with one only for as long as you need it, with a profile folder of its own, and sign in to nothing there that you do not have to.

## Attach

```sh
npx foresay attach --cdp http://127.0.0.1:9222
```

The runtime has to be installed first (`npx foresay install`).

| option | |
|---|---|
| `--cdp <endpoint>` | Required. `http://` or `ws://` on `127.0.0.1`, `[::1]` or `localhost`, with its port. There is no default and no port is scanned |
| `--page <identifier or address>` | Which page to watch where several are open: its identifier, or its whole address where only one page has it |
| `--no-sweeps` | Read no lists of the page |
| `--lists` | Print the lists in full |
| `--jsonl` | Write one event on each line of stdout, and nothing else there |

No other host is taken, no redirect is followed and no proxy is used.

- **One page open:** it is watched.
- **Several:** none is watched. The command lists each page's identifier and address, without query and fragment and without its title, and ends. Run it again with `--page <identifier>`.
- **No page, or no such page:** it says so and ends.

No other page is attached to or read. The browser's list of open pages is asked for once, to find yours.

A first line on stderr names the page that is watched. Its address is printed whole, query and fragment included, as are the addresses of the pages you then visit: check them before you share the output. The speech is then printed as `foresay open` prints it, as you use the page.

## What is limited

The command says this at the start:

- The page was open before Foresay came, so its load was not heard. Reload it yourself to hear a load.
- Links the browser's profile had visited before are not known to be visited.
- Each launch argument below that the browser was started without. None of them stops the attach.

| argument | Without it |
|---|---|
| `--force-renderer-accessibility` | The browser builds its accessibility tree only once asked, which is not how the measured agreement ran |
| `--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty` (Chromium 160 and later) | An image whose alternative text is only spaces is left out, with the name it would give a link around it |
| `--disable-background-timer-throttling`, `--disable-backgrounding-occluded-windows`, `--disable-renderer-backgrounding` | A page behind another window may be slowed, and what it then does is heard late or not at all |

Nothing that acts on the page is available: no window size is set and the page is not brought to the front.

A window or tab that the page opens is not watched, and a line says that one was opened.

## How it ends

| What happens | What the command does | Exit code |
|---|---|---|
| Ctrl+C | Waits for the last speech, and detaches. A second Ctrl+C skips the wait, and still detaches | 130 |
| The page is closed | Says so, and ends | 0 |
| The browser is gone, or another one has its port | Says so, and ends | 1 |
| A failure at the start | Says what failed and what to do | 1 |
| A wrong command line, an address that is not local, or several pages with none named | Says so | 2 |

A connection that is lost while the browser lives is made again, to the same browser and page only, and a line says that what happened in between was not heard.

## What is left behind

Detaching takes Foresay's listener out of the page and leaves the browser, its profile and its tabs as they were, with these exceptions:

- A page that cannot run script at that moment (an open dialog, a busy page) keeps an idle listener that reports to nobody until its next load. Foresay never answers your dialog.
- A browser that has stopped reading its connection keeps it until it reads again.
- If Foresay's engine is itself killed, the listener stays until the page's next load. A killed command is not this case: its engine still detaches.

Where Foresay can tell, the last line says so.

## From your own program

`foresay.connect` does the same: see [A browser that is open already](https://github.com/a11ign/foresay/blob/main/middleware/docs/sdk.md#a-browser-that-is-open-already).
