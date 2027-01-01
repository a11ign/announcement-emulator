const UNPRINTABLE = /[\p{Cc}\u{2028}\u{2029}\u{202A}-\u{202E}\u{2066}-\u{2069}]/gu;

/**
 * `text` from a page, made safe to print: a control character, and a character that reorders what a terminal shows, is written as its escape. So no page can move
 * the cursor, write a link or start a line of its own.
 */
export function printable(text: string): string {
  return text.replaceAll(UNPRINTABLE, escaped);
}

function escaped(character: string): string {
  return String.raw`\u` + Number(character.codePointAt(0)).toString(16).padStart(4, "0");
}
