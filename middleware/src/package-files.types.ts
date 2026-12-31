export type Manifest = { name: string; license: string; files: string[]; };

export type WithFiles = { files: { path: string; }[]; };
