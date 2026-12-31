export type Manifest = { devDependencies: Record<string, string>; exports: Record<string, string | { types?: string; default?: string; }>; };

export type WithImportersSnapshots = { importers: Record<string, { devDependencies: Record<string, { version: string; }>; }>; snapshots: Record<string, { dependencies?: Record<string, string>; }>; };
