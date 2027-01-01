import { readManifest } from "../bundle.ts";
import { LABEL } from "../label.ts";
import { packageVersion } from "../package-version.ts";
import { agreementFor, loadSupported, withListError } from "../supported.ts";
import { FLEET_VIEWPORT } from "../viewport.ts";
import type { Viewport } from "../viewport.types.ts";
import type { Facts } from "./launch.types.ts";
import type { Provenance, SessionViewport } from "./session.types.ts";

/** Where a session's predictions came from, of the `facts` of its start. */
export function provenanceOf(facts: Facts): Provenance {
  const { commit = null, nvda } = readManifest(facts.bundle);
  const { list, error } = loadSupported();
  const agreement = withListError(agreementFor(list, facts.build), error).line;
  const viewport = facts.viewport && measured(facts.viewport);
  return { package: packageVersion(), engine: commit, nvda: nvda?.release ?? null, browserBuild: facts.build, flags: facts.flags, agreement, viewport, label: LABEL };
}

/** The size of `viewport`, and whether it is the one the agreement is measured at. */
function measured(viewport: Viewport): SessionViewport {
  const { width, height } = viewport;
  return { width, height, measured: width === FLEET_VIEWPORT.width && height === FLEET_VIEWPORT.height };
}
