/** HTML made so that nothing from a recording is markup: every value put into it is escaped, unless it is HTML made here. */
import { printable } from "../printable/printable.ts";
import type { Value } from "./html.types.ts";

const ENTITIES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" };

export class Html {
  readonly text: string;

  constructor(text: string) {
    this.text = text;
  }
}

export function html(parts: TemplateStringsArray, ...values: Value[]): Html {
  return new Html(parts.map((part, at) => (at === 0 ? part : `${textOf(values[at - 1] ?? "")}${part}`)).join(""));
}

function textOf(value: Value): string {
  if (value instanceof Html) return value.text;
  if (Array.isArray(value)) return value.map((item) => textOf(item)).join("");
  return escaped(String(value));
}

/** `value` as text of a page: what reorders or controls text is shown as its escape, and what could be markup as its entity. */
const escaped = (value: string): string => printable(value).replaceAll(/[&<>"']/g, (found) => ENTITIES[found] ?? found);
