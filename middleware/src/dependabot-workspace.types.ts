export type Update = { "package-ecosystem": string; directory?: string; directories?: string[]; };

export type Dependabot = { updates: Update[]; };

export type WithPackages = { packages?: string[]; };

export type WithImporters = { importers: Record<string, unknown>; };
