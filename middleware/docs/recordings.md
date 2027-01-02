# Recordings

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

A recording keeps what Foresay predicted in a session, so that you can read it again later. It is written only when you ask for one: by `foresay record`, or by `launch({ recording })`. There is no default folder, and nothing is uploaded.

**Everything in a recording is a prediction. It is advisory and never evidence** of what NVDA says.

- [Record and replay](#record-and-replay)
- [Predicting again](#predicting-again)
- [Compare two recordings](#compare-two-recordings)
- [A report to read in a browser](#a-report-to-read-in-a-browser)
- [From the SDK](#from-the-sdk)
- [What is masked](#what-is-masked)
- [What can remain](#what-can-remain)
- [Keeping and deleting](#keeping-and-deleting)
- [A recording that is not whole](#a-recording-that-is-not-whole)
- [What is refused](#what-is-refused)

You need what [`foresay open`](standalone.md#what-you-need) needs.

## Record and replay

```sh
npx foresay record https://example.com --output checkout.foresay
npx foresay replay checkout.foresay
```

`record` works as `foresay open` does and takes its [options](standalone.md#options). Use the page, then close the browser or press Ctrl+C. It tells you first what the file will hold, and at the end where the file is and whether it is complete.

A file that is there already is not written over. `--force` replaces it.

`replay` prints the predictions the file holds, without a browser and without waiting between lines. `--lists` prints the lists in full, and `--jsonl` writes one event on each line of stdout. It exits 0, or 1 for a file that is refused, or 2 for a wrong command line.

## Predicting again

There are two kinds of replay, and they are not the same.

| | `replay <file>` | `replay <file> --recompute` |
|---|---|---|
| shows | the predictions as they were made | new predictions from the installed runtime |
| needs | any recording | one made with `record --with-input` |
| uses | the file alone | the installed runtime, and no browser |

**A transcript of speech cannot give new predictions.** Predictions are made from the pages and keys the engine was told of, so only a file that holds them can be run again:

```sh
npx foresay record https://example.com --output checkout.foresay --with-input
npx foresay replay checkout.foresay --recompute
```

`--with-input` keeps **the whole of every page you visit** as the engine read it, masked as below. The file is much larger and much more sensitive. It cannot be run again if the installed runtime reads another version of these rows, or if the session ended before all of them were written.

## Compare two recordings

```sh
npx foresay diff before.foresay after.foresay
```

`diff` prints what the second recording predicts differently, page by page: `+` for a line that is added, `-` for one that is left out, and `~` for one that is in both at another place: elsewhere in the order, or with another cause or element. It exits 0 for no difference, 1 for a difference, and 2 where the two cannot be compared.

```
page /
  - focus   Save, button
  + focus   Help, link
  - list    headings (load): Sign in, heading, level 2
  ~ list    formFields (load): Save, button
```

- Pages are matched by their path, in the order they were shown. A page that both show, in another order, is named as such and its lines are marked `~`. The host and the port are named above the differences and do not count, so a site served on your machine can be compared with the same site elsewhere. Of a `file:` address the file's name counts.
- Within a page, the announcements, the flags and each list are compared separately. A line matches one with the same words, the same cause and the same element.
- Times are not compared. Lines are taken in the order they were told, as `replay` prints them.
- Two recordings made with another viewport, one with lists and one with `--no-sweeps`, or of another version of the file format, are refused. Another runtime, NVDA release or browser is allowed, and each is named: comparing them is a use of `diff`.
- A recording that is not whole is compared, with a warning first. What is missing from it can look like a line that was left out.
- Each recording codes the query values of an address afresh. Where a page shows its own address as text, that line differs between any two recordings.
- A page with very many changed lines, about 6,000 against 6,000, is too large to compare, and `diff` says so.

## A report to read in a browser

```sh
npx foresay report checkout.foresay --format html
```

`report` writes `checkout.foresay.html` and prints its path. The page shows where the recording came from, and for each page its announcements, flags and gaps in a table, and its lists. A page that is there already is not written over; `--force` replaces it.

The report is one file with no script, link, form or image, and it forbids the browser to load anything. It holds what the recording holds, so **it is as sensitive as the recording**: it too is made readable by you alone, and it stays until you delete it.

## From the SDK

```ts
import { compareRecordings, foresay, htmlReport, readRecording, replayRecording } from "@a11ign/foresay/core";

const session = await foresay.launch({ recording: { path: "checkout.foresay" } });
try {
  await session.navigate("https://example.com");
  await session.drain();     // without this the recording says that it is incomplete
} finally {
  await session.close();     // the file is written here
}

const { header, events, end } = await readRecording("checkout.foresay");
const again = await replayRecording("checkout.foresay", { recompute: false });

const comparison = compareRecordings(await readRecording("before.foresay"), await readRecording("after.foresay"));
console.log(comparison.added, comparison.omitted, comparison.moved, comparison.pages);
const page = htmlReport(await readRecording("checkout.foresay"));   // a string; write it where you keep such files
```

`recording` takes `path`, `withInput` and `overwrite`. A file that cannot be written refuses the launch before a browser opens. A write that fails later is an `error` event with `where: "recording"`, and the session goes on.

`compareRecordings` throws a `ForesayError` with the code `recording-incompatible` where the two cannot be compared.

## What is masked

A recorded session masks what you type, **in the file and in what is printed while you record**. There is no option that records typed text.

- A typed character is kept as `*`, and NVDA's wording for it is "star".
- The value of a field you can type in is kept as bullets.
- A word of the page that repeats 4 or more typed characters is kept as bullets. This also hides a word you typed that the page happens to use: type "button" and that word is hidden too.
- Where Foresay cannot be sure that it has heard all that was typed, for example as a page or a frame closes, or while a page shows an alert, it hides all the words of what it read then.

In the file, not on the screen, an address also loses its user name and password. Each query value and the fragment become a random code of the same length, and of a `file:` address the file's name stays and its folder becomes a code. While you record, the screen shows addresses as `foresay open` does.

## What can remain

**Treat a recording as sensitive.** It holds what the pages showed.

- Words a page shows of itself: your name in a heading, an order number, a token the server printed.
- A token in the **path** of an address.
- A password or token that the page itself shows outside its field where it is under 4 characters, changed in form (encoded or split), or was pasted into a password field.
- **A field in a closed shadow root** cannot be read, so what is typed into it may not be masked. Where Foresay can tell, the recording says so and the command warns you.
- **Text the page showed before you typed it** is not masked.

To look through a file before you give it to anybody: `gunzip -c checkout.foresay | less`. It is gzip over lines of JSON. In the first line, `typedTextMasked` says that the mask was on; whether every typed field could be read is `fullyMasked` in the last line.

## Keeping and deleting

The file is made readable by you alone (mode 0600). It stays until you delete it: Foresay removes no recording. Delete it as any file, and delete the copies you made of it.

While a session is recorded the file is `<name>.part`, and it gets its name only when it is whole. A command that was killed leaves the `.part` file, which is refused; delete it. With `--with-input` the engine's rows are first kept in a private folder under the temporary folder, which is removed when the session ends, and by the next recording where the program was killed.

## A recording that is not whole

A recording says when it does not hold all of its session, and `replay` warns first: the session was not drained, the engine ended, events of the page were lost, lists were not read, something predicted was not of the shape a recording holds, or the file reached its limit: 512 MB unpacked, or ten million values in its events.

A recording in which nothing was predicted says so. That is not proof that NVDA would say nothing.

## What is refused

A file is checked in whole before any of it is shown. One that is damaged, cut short, of a later format, of the wrong shape or past the limits is refused with the reason. A recording is not signed, so the checks say that it is well formed and not who made it: do not take one from somebody you do not trust as a record of what happened.

The [limits of `foresay open`](standalone.md#limits) hold for a recording too.
