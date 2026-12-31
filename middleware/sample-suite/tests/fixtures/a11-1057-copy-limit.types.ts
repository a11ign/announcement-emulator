export type CopyResult = { kill: () => void; note: () => unknown; };

export type AttachedResult = { overLimit?: { mb: number; }; };
