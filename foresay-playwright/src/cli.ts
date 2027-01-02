#!/usr/bin/env node
import { doctorCommand } from "./commands/doctor.ts";
import { testCommand } from "./commands/test.ts";

const COMMANDS = [testCommand, doctorCommand];

const USAGE = `foresay-playwright <command>

${COMMANDS.map((command) => command.usage).join("\n")}

Everything this prints about speech is a prediction, never a reading of NVDA, and never evidence.`;

async function main(argv: string[]): Promise<number> {
  const [name, ...rest] = argv;
  const command = COMMANDS.find((known) => known.name === name);
  if (command) return command.run(rest);
  console.log(USAGE);
  return name ? 1 : 0;
}

try {
  process.exit(await main(process.argv.slice(2)));
} catch (error) {
  console.error((error as Error).message);
  process.exit(1);
}
