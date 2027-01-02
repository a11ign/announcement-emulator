import type { Answer } from "./mcp.types.ts";

/** What a tool does, once its arguments have been checked. */
export type Work = () => Answer | Promise<Answer>;
