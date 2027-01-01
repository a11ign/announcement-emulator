const BLINK_SETTINGS = "--blink-settings=";

/** `args` with every `--blink-settings` of them in one: of two, the browser goes by the last alone. */
export function withOneBlinkSettings(args: string[]): string[] {
  const settings = args.filter((arg) => arg.startsWith(BLINK_SETTINGS)).map((arg) => arg.slice(BLINK_SETTINGS.length));
  const others = args.filter((arg) => !arg.startsWith(BLINK_SETTINGS));
  return settings.length ? [...others, BLINK_SETTINGS + settings.join(",")] : others;
}
