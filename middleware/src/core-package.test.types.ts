export interface Command { command: string; args: string[]; folder: string; }

export interface Consumer { folder: string; }

/** What is read of the packed `package.json`. */
export interface PackedManifest { peerDependencies?: object; }
