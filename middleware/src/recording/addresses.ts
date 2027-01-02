/**
 * What a recording keeps of an address. It loses its user name and password, and each query value and the fragment become a code made at random, the same code for the
 * same value within one recording, so that the engine still tells one page from another. A code is as long as what it stands for, as a tree names places in its text
 * by their offsets. Of a `file:` address the file's name stays, and its folder is a code.
 */
import { randomInt } from "node:crypto";

const ADDRESS = /(?:https?|wss?|file):\/\/[^\s"'<>`|]+/gi;
/** What ends a sentence or a bracket around an address, and is no part of it. */
const AFTER = /[.,;:!)\]}]+$/;
const LETTERS = "abcdefghijklmnopqrstuvwxyz0123456789";

export class Addresses {
  private readonly codes = new Map<string, string>();

  /** `value` with every address in its strings as it is kept; `value` itself is not changed. */
  hide(value: unknown): unknown {
    if (typeof value === "string") return value.replaceAll(ADDRESS, (found) => this.address(found));
    if (Array.isArray(value)) return value.map((item) => this.hide(item));
    if (!value || typeof value !== "object") return value;
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, this.hide(item)]));
  }

  private address(found: string): string {
    const tail = AFTER.exec(found)?.[0] ?? "";
    const [, scheme = "", authority = "", path = "", query, fragment] = /^([a-z]+:\/\/)([^/?#]*)([^?#]*)(\?[^#]*)?(#.*)?$/i.exec(found.slice(0, found.length - tail.length)) ?? [];
    const host = authority.slice(authority.lastIndexOf("@") + 1);
    const where = scheme.toLowerCase() === "file://" ? this.file(path) : path;
    return `${scheme}${host}${where}${this.query(query)}${this.fragment(fragment)}${tail}`;
  }

  private file(path: string): string {
    const name = path.lastIndexOf("/");
    return name <= 0 ? path : `/${this.code(path.slice(1, name))}${path.slice(name)}`;
  }

  /** A `query` with its names kept and its values coded. A part with no `=` is all value. */
  private query(query: string | undefined): string {
    if (query === undefined) return "";
    const parts = query.slice(1).split("&", Number.MAX_SAFE_INTEGER).map((part) => {
      const value = part.indexOf("=") + 1;
      return `${part.slice(0, value)}${this.code(part.slice(value))}`;
    });
    return `?${parts.join("&")}`;
  }

  private fragment(fragment: string | undefined): string {
    return fragment === undefined ? "" : `#${this.code(fragment.slice(1))}`;
  }

  private code(value: string): string {
    const known = this.codes.get(value);
    if (known !== undefined) return known;
    const made = Array.from({ length: value.length }, () => LETTERS[randomInt(LETTERS.length)]).join("");
    this.codes.set(value, made);
    return made;
  }
}
