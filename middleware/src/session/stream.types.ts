import type { SessionEvent } from "./session.types.ts";

export type Listener = (event: SessionEvent) => void;

export type Unsubscribe = () => void;
