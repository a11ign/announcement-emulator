/** What a production exam's `coverage.json` says: for each build, the units in the figure of all the units NVDA said. */
export interface Coverage {
  readings: Record<string, { inFigure: number; all: number; }>;
}

/** What the README says of one build's Linux reading, each figure as it is written. */
export interface LinuxFigures { figure: string; inFigure: string; all: string; coverage: string; leftOutMissed: string; }

/** What a macOS reading's `rates.json` says of it: the units of the figure, and the pages compared. */
export interface MacosRates { headline: { agreed: number; units: number; }; pages: number; }
