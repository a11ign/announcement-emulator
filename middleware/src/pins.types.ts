export interface Pin { file: string; sha256: string; bytes: number; }

export interface Pins { version: string; bundles: Record<string, Pin>; }
