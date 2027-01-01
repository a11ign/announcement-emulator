import type { Chromium } from "./chromium.ts";
import type { Engine } from "./engine.types.ts";
import type { Pages } from "./pages.ts";
import type { Timeouts } from "./session.types.ts";
import type { EventStream } from "./stream.ts";

export interface SessionParts {
  id: string;
  engine: Engine;
  chromium: Chromium;
  pages: Pages;
  stream: EventStream;
  timeouts: Timeouts;
}
