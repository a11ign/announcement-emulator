export type WithPort = { port: number; };

export type WithRepository = { repository: unknown; };

export interface InstallOptions {
  env?: NodeJS.ProcessEnv; platform?: string; log?: (line: string) => void;
  /** Where the version's Release is served, with its trailing slash, in place of github.com's. A seam for the tests: nothing sets it, and the default URL is never fetched in a test. */
  releaseBase?: string;
}

/** Where a bundle comes from: the Release of the package's version, or the mirror a team set. `via` is how the error names it. */
export interface BundleSource { url: string; via: string; }

export type WithUrl = { url?: unknown; };

export type ManifestWithRepository = { repository?: unknown; };
