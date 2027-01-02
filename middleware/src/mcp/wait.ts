import { once } from "node:events";

import type { EventKind, Session } from "../session/session.types.ts";
import type { Wait } from "./mcp.types.ts";

/**
 * Resolves once `isDone` of the `wait` holds, looked at after each event of `kinds` of `session`; or once the session has ended, its `ms` have gone or its
 * `signal` is aborted. It leaves no listener behind.
 */
export async function waitFor(session: Session, kinds: EventKind[], wait: Wait): Promise<void> {
  const { ms, signal, isDone } = wait;
  if (isDone() || signal.aborted || ms <= 0) return;
  const found = new AbortController();
  const stops = kinds.map((kind) => session.on(kind, () => { if (isDone()) found.abort(); }));
  stops.push(session.on("status", ({ status }) => { if (status === "closed") found.abort(); }));
  await once(AbortSignal.any([signal, found.signal, AbortSignal.timeout(ms)]), "abort");
  for (const stop of stops) stop();
}
