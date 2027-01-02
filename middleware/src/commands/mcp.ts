import type { Command } from "./commands.types.ts";

/** Runs the server over `arguments_`. It is loaded by this command alone: it brings the MCP SDK with it. */
async function run(arguments_: string[]): Promise<number> {
  const { serve } = await import("../mcp/serve.ts");
  return await serve(arguments_);
}

export const mcpCommand: Command = {
  name: "mcp",
  usage: `  mcp [--browser <path>] [--no-sandbox] [--max-sessions <n>] [--idle-minutes <n>] [--max-minutes <n>]
                     serve Foresay over MCP on stdin and stdout, for an assistant that starts it`,
  run,
};
