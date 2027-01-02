import type { RuntimeRecord } from "@a11ign/foresay/integration";

/** A made worker is the records its runtime sent. */
export type MadeWorker = RuntimeRecord[];

export type MadeAttachment = { name: string; body: Buffer; };

export type MadeReport = { predictedSpeech: { text: string; }[]; };
