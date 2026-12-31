export type AXNode = { ignored?: boolean; role?: { value?: unknown; }; name?: { value?: unknown; }; backendDOMNodeId?: number; };

export type ScrollThroughOptions = { redrawCapMs?: number; };

export type WaitForSettleOptions = { capMs?: number; };

export type OnCrash = () => void;
