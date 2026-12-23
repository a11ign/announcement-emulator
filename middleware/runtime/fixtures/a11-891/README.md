# A11-891: alerts

Recordings (`AE_RECORD`) of pages made up for this, read by the runtime in Playwright 1.66.0's Chromium (160.0.8195.19). Each page is shown, waits, and then one script runs:

| Recording | What the script does |
|---|---|
| `added` | adds a `role="alert"` with the heading "Error List" and a list of three errors |
| `shown` | shows a hidden alert that holds a paragraph |
| `text` | puts text into an empty alert the page already had |
| `description` | adds an alert with `aria-describedby`, a heading and a "Try again" button |
| `focused` | shows a hidden alert and focuses its button |
| `closing` | marks a field invalid, adds an alert with its message, and closes the page before the tree is read |
