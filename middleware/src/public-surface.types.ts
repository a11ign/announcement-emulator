export interface Manifest { exports: Record<string, string | { default: string }>; bin: Record<string, string>; peerDependencies?: Record<string, string>; peerDependenciesMeta?: object; dependencies?: Record<string, string>; engines: Record<string, string> }

export interface Scenario { records?: object[]; steps?: object[]; isExitingEarly?: boolean }

export interface Attached { name: string; contentType: string; body: Buffer }

export interface Annotated { type: string }

export type Said = Pick<Console, "log" | "error">;

export type Work = () => Promise<void>;
