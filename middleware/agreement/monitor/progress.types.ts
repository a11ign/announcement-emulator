type Panel = { type: string; title: string; gridPos: { y: number; }; targets: { expr: string; instant?: boolean; }[]; };

export type WithTitle = { title: string; };

export type WithPanels = { panels: Panel[]; };

export type ReadingOptions = { overLimit: boolean; };
