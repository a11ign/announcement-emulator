/** What a production exam's `coverage.json` says: for each build, the units in the figure of all the units NVDA said. */
export interface Coverage {
  readings: Record<string, { inFigure: number; all: number; }>;
}
