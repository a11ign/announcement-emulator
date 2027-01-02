import type { StdioServerHandle } from "@modelcontextprotocol/server/stdio";

import type { Stop } from "../open/open.types.ts";
import type { Host, ServerSettings } from "./mcp.types.ts";
import type { Sessions } from "./sessions.ts";

/** Says that the client is gone. */
export type Gone = () => void;

export type Streams = Pick<Host, "stdin" | "stdout" | "stderr">;

export type Read = { settings: ServerSettings; problem: null; } | { settings: null; problem: string; };

export interface Serving { sessions: Sessions; server: StdioServerHandle; stop: Stop; }
