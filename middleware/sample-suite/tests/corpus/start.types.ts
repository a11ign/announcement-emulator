export type HeldKeys = Record<"keydown" | "keyup", Set<(event: KeyboardEvent) => void>>;
