import type { RunEnv as RunEnvironment } from "./run.types.ts";

export const RUN_ENV = "ANNOUNCEMENT_EMULATOR_RUN";

export function readRun(environment: NodeJS.ProcessEnv = process.env): RunEnvironment | null {
  const text = environment[RUN_ENV];
  return text ? (JSON.parse(text) as RunEnvironment) : null;
}

export function publishRun(run: RunEnvironment, environment: NodeJS.ProcessEnv = process.env): void {
  environment[RUN_ENV] = JSON.stringify(run);
}
