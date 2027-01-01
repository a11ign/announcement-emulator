#!/usr/bin/env node
import { COMMANDS } from "./commands/index.ts";

const USAGE = `foresay <command>

${COMMANDS.map((command) => command.usage).join("\n")}

Everything this prints about speech is a prediction, never a reading of NVDA, and never evidence.`;

async function main(argv: string[]): Promise<number> {
  const [name, ...rest] = argv;
  const command = COMMANDS.find((known) => known.name === name);
  if (command) return command.run(rest);
  console.log(USAGE);
  return name ? 1 : 0;
}

main(process.argv.slice(2)).then((code) => process.exit(code), (error: Error) => { console.error(error.message); process.exit(1); });
