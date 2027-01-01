/** A run of one test whose one utterance has the rate the figure gives its shape; `text` is the utterance's line, as the report writes it. */
export interface Shaped {
  rate?: Record<string, unknown>; text: string; line?: string; row?: Record<string, unknown>; measured?: boolean;
}

export type ReportTest = { title: string; file?: string; data: Record<string, unknown>; text?: string; };

export type CheckRatesR = { report: string; run: string; };
