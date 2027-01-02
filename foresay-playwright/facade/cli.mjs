#!/usr/bin/env node
import { runForesay } from "@a11ign/foresay-playwright/facade";

try {
  const code = await runForesay(process.argv.slice(2));
  // nothing back: the command is core's, which ends the process itself
  if (code !== undefined) process.exit(code);
} catch (error) {
  console.error(error.message);
  process.exit(1);
}
