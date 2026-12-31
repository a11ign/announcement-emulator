export const RUN_PREFIX: string;
export function privateBase(environment?: Record<string, string | undefined>): string;
export function makeRunTemporary(environment?: Record<string, string | undefined>): string;
export function removeRunTemporary(dir: string): void;
export function setup(): void;
export function teardown(): void;
