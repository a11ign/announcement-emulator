/** Where the runtime bundle is looked for, and what is in it. The layout is the one `bundle/build.sh` writes. */
export interface BundleManifest {
  name: string;
  platform: string;
  /** The SPDX identifier of the runtime: `GPL-3.0-or-later`. The package that starts it is Apache-2.0. */
  license?: string;
  nvda: { release: string; commit: string; };
  /** The Chromium milestone the mapping tables were read from (pins.env `CHROME`). Not a browser: the bundle holds none. */
  chromiumTables: string;
  python: string;
  commit: string;
}
