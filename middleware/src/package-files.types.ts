export type Manifest = { name: string; license: string; files: string[]; dependencies?: Record<string, string>; peerDependencies?: Record<string, string>; peerDependenciesMeta?: Record<string, { optional?: boolean; }>; };

export type WithFiles = { files: { path: string; }[]; };
