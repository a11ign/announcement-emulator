import type { Viewport } from "./viewport.types.ts";

export type WrapperForResult = { argv: string[]; wrapper: string; };

export type ViewportFromResult = { viewport: Viewport | null | undefined; rest: string[]; };

export type ConfigFromResult = { path: string; rest: string[]; };
