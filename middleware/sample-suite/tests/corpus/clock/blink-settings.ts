const BLINK_SETTINGS = "--blink-settings=";

/** `commandLine` with every `--blink-settings` of it in one: of two, the browser goes by the last alone. */
export function withOneBlinkSettings(commandLine: string[]): string[] {
  const settings = commandLine.filter((argument) => argument.startsWith(BLINK_SETTINGS)).map((argument) => argument.slice(BLINK_SETTINGS.length));
  const others = commandLine.filter((argument) => !argument.startsWith(BLINK_SETTINGS));
  return settings.length > 0 ? [...others, BLINK_SETTINGS + settings.join(",")] : others;
}
