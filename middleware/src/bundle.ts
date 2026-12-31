import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

import type { BundleManifest } from "./bundle.types.ts";

export const platformId = (platform = process.platform, arch = process.arch): string => `${platform}-${arch}`;

export const bundleName = (version: string, platform = platformId()): string => `${version}-${platform}`;

export const layout = (root: string) => ({
  root,
  python: join(root, "python", "bin", "python3"),
  runtime: join(root, "middleware", "runtime", "main.py"),
  manifest: join(root, "bundle.json"),
});

export const isInstalled = (root: string): boolean => existsSync(layout(root).manifest);
export const readManifest = (root: string): BundleManifest => JSON.parse(readFileSync(layout(root).manifest, "utf8"));

/** The installed bundle for this package version: an explicit path (ANNOUNCEMENT_EMULATOR_BUNDLE) first, else the cache's. */
export function findBundle(version: string, environment: NodeJS.ProcessEnv = process.env): string | null {
  const directory = environment.ANNOUNCEMENT_EMULATOR_BUNDLE ?? join(cacheRoot(environment), bundleName(version));
  return isInstalled(directory) ? directory : null;
}

/** The cache root, as Playwright's PLAYWRIGHT_BROWSERS_PATH is the browsers': an environment variable moves it. */
export function cacheRoot(environment: NodeJS.ProcessEnv = process.env, platform = process.platform): string {
  if (environment.ANNOUNCEMENT_EMULATOR_PATH) return environment.ANNOUNCEMENT_EMULATOR_PATH;
  if (platform === "darwin") return join(homedir(), "Library", "Caches", "announcement-emulator");
  return join(environment.XDG_CACHE_HOME ?? join(homedir(), ".cache"), "announcement-emulator");
}

export class BundleMissing extends Error {
  constructor(version: string) {
    super(`foresay: no runtime bundle for ${version} on ${platformId()} (looked in ${cacheRoot()}). Run: npx foresay install`);
  }
}
