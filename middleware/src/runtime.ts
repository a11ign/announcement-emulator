import { layout } from "./bundle.ts";
import type { RuntimeCommand, RuntimeOptions } from "./runtime.types.ts";

/**
 * The runtime is a separate process (ADR 0047, Decision 3): it is started with the bundle's own Python, and this package reads the JSON lines it writes and
 * imports nothing from it. One runtime serves one Playwright worker, because NVDA's state is one per process. `session/engine.ts` runs it.
 */

/**
 * How the runtime of `bundle` is started for the browser that `browser` tells of, with the switches `options` ask for: its Python, its arguments and its environment.
 */
export function runtimeCommand(bundle: string, browser: string[], options: RuntimeOptions = {}): RuntimeCommand {
  const files = layout(bundle);
  return {
    file: files.python,
    args: ["-I", files.runtime, ...browser, ...(options.sweeps === false ? ["--no-sweeps"] : []), ...(options.verify ? ["--verify"] : []), ...(options.followNvdaFocus ? ["--follow-nvda-focus"] : []), ...(options.scrollAsNvda ? ["--scroll-as-nvda"] : []), ...(process.env.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS ? ["--report-focus"] : [])],
    env: { ...process.env, EMU_DOWNLOADS: bundle, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" },
  };
}
