export type Work = () => void;

/** `console.error` while a test holds it. */
export interface Taken { said: unknown[]; restore: () => void; }
