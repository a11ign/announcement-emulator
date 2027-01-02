/** The predictions of a recording by page, as its lines are compared and shown. */
import { isBlankStart, isPrediction } from "../open/lines.ts";
import { startOf } from "../recording/told.ts";
import type { EventOf, SessionEvent } from "../session/session.types.ts";
import type { Element, Line, PredictedPage } from "./comparison.types.ts";
import type { Keyed, Made } from "./pages.types.ts";

/**
 * The pages of `events` with what each predicted. Speech starts a page where it is of another one than the speech before; a list or a flag, which can be told
 * after the next page is there, joins the last one of its own page.
 */
export function pagesOf(events: SessionEvent[]): PredictedPage[] {
  const start = startOf(events);
  const pages = new Pages<PredictedPage>((key, url) => ({ key, path: pathOf(url), url, lines: [] }));
  const shown = events.filter((each) => isOfAPage(each, start));
  for (const event of shown) pages.of(event).lines.push(...linesOf(event));
  return pages.all;
}

/** The path of `url`, by which the same page of two recordings is found. Of a `file:` address the name alone, as its folder is a code of its recording. */
export function pathOf(url: string): string {
  if (!URL.canParse(url)) return url;
  const { protocol, pathname } = new URL(url);
  return protocol === "file:" ? pathname.slice(pathname.lastIndexOf("/") + 1) : pathname;
}

/** Puts events, as they come, each with its page. */
export class Pages<P extends Keyed> {
  readonly all: P[] = [];
  private spoken: P | undefined;
  private readonly made: Made<P>;

  constructor(made: Made<P>) {
    this.made = made;
  }

  /** The page of `event`. One that names no address, as an error can, is of the page that was spoken of last. */
  of(event: SessionEvent): P {
    const url = event.page?.url ?? "";
    const key = `${event.page?.id} ${pathOf(url)}`;
    const page = this.found(event, url ? key : this.spoken?.key ?? key) ?? this.added(this.made(key, url));
    if (event.kind === "speech") this.spoken = page;
    return page;
  }

  private found({ kind }: SessionEvent, key: string): P | undefined {
    if (kind !== "speech") return this.last(key);
    return [this.spoken, this.all.at(-1)].find((page) => page?.key === key);
  }

  /** The last page of `key`. `findLast` is not in the library the package is built with. */
  private last(key: string): P | undefined {
    for (let at = this.all.length - 1; at >= 0; at -= 1) if (this.all[at]?.key === key) return this.all[at];
    return undefined;
  }

  private added(page: P): P {
    this.all.push(page);
    return page;
  }
}

/** Whether `event` shows that a page was there, from `start` on: a page that nothing is predicted for is a page all the same. */
export function isOfAPage(event: SessionEvent, start: number): boolean {
  const url = event.page?.url;
  if (isBlankStart(event, start)) return false;
  return (!!url && url !== "about:blank") || event.kind === "speech" || event.kind === "flag" || isPrediction(event);
}

function linesOf(event: SessionEvent): Line[] {
  if (event.kind === "speech") return [speechLine(event)];
  if (event.kind === "list") return listLines(event);
  return event.kind === "flag" ? [flagLine(event)] : [];
}

function flagLine({ flag, detail, trigger = "" }: EventOf<"flag">): Line {
  return { sequence: "flag", action: trigger, cause: "flag", text: `${flag}: ${detail}` };
}

/** The line of `speech`. Its element is the engine's own record of it, which another engine may not give. */
function speechLine(speech: EventOf<"speech">): Line {
  const { role = "", name = "" } = (speech.source?.node ?? {}) as Element;
  return { sequence: "speech", action: JSON.stringify([speech.cause, role, name]), cause: speech.cause, text: speech.text };
}
function listLines({ lists, trigger = "" }: EventOf<"list">): Line[] {
  return Object.entries(lists).flatMap(([kind, items]) => (Array.isArray(items) ? items : []).map((item: unknown) => (
    { sequence: `list ${trigger} ${kind}`, action: trigger, cause: "list", text: `${kind}${trigger ? ` (${trigger})` : ""}: ${typeof item === "string" ? item : JSON.stringify(item)}` }
  )));
}
