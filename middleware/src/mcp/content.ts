/** What of a page may leave, built field by field: nothing of an event is passed on as it is. */
import type { EventPage } from "../session/session.types.ts";
import { LIMITS } from "./limits.ts";
import type { FromPage, PageAnswer } from "./mcp.types.ts";

export function pageAnswer(page: EventPage | null): PageAnswer | null {
  if (!page) return null;
  const address = page.url === null ? null : cleanAddress(page.url);
  if (address === null) return { untrustedPageContent: true, id: page.id, url: null };
  return { id: page.id, ...fromPage("url", address) };
}

/** `address` with no user information, query or fragment, any of which can hold a secret. */
function cleanAddress(address: string): string | null {
  if (!URL.canParse(address)) return null;
  const url = new URL(address);
  url.username = "";
  url.password = "";
  url.search = "";
  url.hash = "";
  return url.href;
}

/** `value` under the field `name`, marked as the page's, and cut where it is longer than one text may be. */
export function fromPage<Name extends string>(name: Name, value: string): FromPage & Record<Name, string> {
  const isCut = value.length > LIMITS.characters;
  const text = isCut ? value.slice(0, LIMITS.characters) : value;
  return { untrustedPageContent: true, [name]: text, ...(isCut && { cut: true }) } as FromPage & Record<Name, string>;
}

/** As many of `items`, from the first, as fit in one answer, and no more than `most`. */
export function fitting<Item>(items: Item[], most = Infinity): Item[] {
  let bytes = 0;
  const firstOver = items.findIndex((item, index) => {
    bytes += Buffer.byteLength(JSON.stringify(item)) + 1;
    return bytes > LIMITS.bytes || index >= most;
  });
  return firstOver === -1 ? items : items.slice(0, firstOver);
}
