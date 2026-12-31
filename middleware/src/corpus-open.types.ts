export type SetViewportSize = { width: number; height: number; };

export type WarningsWork = () => Promise<void>;

export type ListenedArrives = () => Promise<void>;

export type Heard = (event: unknown) => void;

export type OnListener = (event: unknown) => void;

export type Asked = () => boolean;

export type WaitForFunctionListens = () => boolean;

export type WaitForFunctionOptions = { timeout: number; };

export type Arrive = () => void;

export type PageWithListener = { __aeKeys?: boolean; };
