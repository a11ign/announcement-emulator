# Foresay over MCP

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

`foresay mcp` is a server of the [Model Context Protocol](https://modelcontextprotocol.io), over stdin and stdout, so that an assistant that builds a page can ask what would be said of it.

**Everything it answers is a prediction. It is advisory and never evidence** of what NVDA says, and it does not replace testing with NVDA.

- [Start it](#start-it)
- [The tools](#the-tools)
- [Limits](#limits)
- [What reaches the assistant](#what-reaches-the-assistant)
- [Errors](#errors)
- [Ending](#ending)

## Start it

You need what [Foresay without a test runner](standalone.md) needs: Node 20 or later, Chrome, Chromium or Edge, and the runtime (`npx foresay install`). The server needs no other package and no Playwright.

The assistant's program starts the server itself. Foresay writes no settings: to offer it in one project, add this to that project's own file for MCP servers (`.mcp.json` for many programs), with Foresay installed in the project:

```json
{
  "mcpServers": {
    "foresay": { "command": "npx", "args": ["--no-install", "foresay", "mcp"] }
  }
}
```

What you decide is an option of the command, and no tool can set it:

| option | default | |
|---|---|---|
| `--browser <path>` | `FORESAY_BROWSER`, or the first compatible one installed | The browser to start |
| `--no-sandbox` | the sandbox is on | For pages you trust |
| `--max-sessions <n>` | 3 | Sessions at a time |
| `--idle-minutes <n>` | 15 | A session with no call for this long is closed |
| `--max-minutes <n>` | 120 | A session this old is closed |

## The tools

No tool presses a key, clicks, navigates an open page or runs script. You act in the window, or the assistant acts by its own means.

| tool | takes | gives |
|---|---|---|
| `open_session` | `url` (`http:` or `https:`), `headless` (default `false`, so a window opens) | The session, its page and a cursor from just before the load. `loading: true` where the page had not finished loading in 35 s, or when the call had to answer. A server that does not answer at all in 30 s fails the call |
| `read_speech` | `session`, `cursor`, `waitMs` (0 to 10000) | The speech, gaps, errors and the end of the session after the cursor, and the next cursor. With `waitMs` it waits for the first new speech |
| `current_focus` | `session` | The speech last predicted for a focus change, and its age. It asks the page nothing |
| `list_headings`, `list_links` | `session` | The list as the page was last read, with its time and page |
| `list_flags` | `session` | The flags, and whether all of it was told (`complete`, `incomplete`) |
| `close_session` | `session` | Closes the session and its browser |

A list is marked `stale: true` when the page's address has changed since it was read, or a later list could not be read. **Other changes of the page cannot be told.** Before the first list has been read, the lists and flags are waited for up to 10 s.

## Limits

An answer holds at most 100 events, and 64 KB of events or list items (the protocol carries them twice, as text and as structure), and says `more: true` where there is more. A text longer than 4000 characters is cut, and says `cut: true`. A `cursor` past the newest event is answered with the newest. A session keeps 200 flags and the last 1000 events; a cursor older than those gives a `gap` with the number that is missing.

## What reaches the assistant

- **What a page says.** Text a page wrote, and what is predicted from it, is only in the fields `predictedText`, `name` and `url`, each in an object marked `untrustedPageContent: true`. The server tells the assistant not to follow it. A page can still hold text written to mislead an assistant.
- **What you type.** Text typed into a plain field is **not masked** and reaches the assistant, as its echo is part of what is predicted. A password field is said as NVDA says one. Do not type secrets into a page the assistant reads.
- **Addresses** lose their user information, query and fragment. A secret in an address's path stays.
- No answer holds the browser's debugging address or port, its profile folder or its launch flags.

## Errors

A call that fails answers `isError` with a `code`, a `message` and `whatToDo`. The codes are those of [the SDK](sdk.md), and `unavailable` (not read yet, or nothing to give), `unknown-session`, `session-ended` (with `why`), `too-many-sessions` and `timeout`. Arguments of the wrong shape are refused by the protocol itself. The words never quote the page or your machine.

## Ending

The server and its sessions are one program's alone: another cannot name them. When the program closes the server, or sends it a signal, every session is closed. If the server is killed outright, the browser and the runtime still end with it, and the browser's temporary profile folder stays until Foresay next starts.
