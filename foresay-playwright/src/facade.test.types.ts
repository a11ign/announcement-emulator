export interface FacadeManifest {
  name: string;
  private: boolean;
  exports: Record<string, string | Record<"types" | "default", string>>;
  bin: Record<string, string>;
  dependencies: Record<string, string>;
  peerDependencies: Record<string, string>;
  peerDependenciesMeta: Record<string, unknown>;
  engines: Record<string, string>;
}

export interface HeldSurface {
  targets: Record<string, unknown>;
  exports: Record<string, string[]>;
  bins: Record<string, string>;
  peers: Record<string, string>;
  peerNotes: Record<string, unknown>;
  engines: Record<string, string>;
}

export interface HeldCommands {
  dispatched: string[];
}
